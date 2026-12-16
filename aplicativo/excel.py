"""Excel isolado por execução. O processo pai acompanha progresso e tempo limite."""
from __future__ import annotations
from datetime import datetime, date, timedelta
from pathlib import Path
import multiprocessing as mp
import time
import re
import os
import shutil
import gc
import tempfile
import backups
from monitor import source_stamp


class Review(Exception):
    pass


class Busy(Exception):
    pass


def items(collection):
    for i in range(1, collection.Count + 1):
        yield collection.Item(i)


def status_file(path):
    st = path.stat()
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def replace_xls(original,updated,fingerprint):
    """A API Unicode do Windows recebe primeiro o destino. Manter o original como backup."""
    import ctypes
    from ctypes import wintypes as wt
    folder=backups.folder(original)
    folder.mkdir(exist_ok=True)
    backup=folder/(datetime.now().strftime('%Y%m%d-%H%M%S-%f_')+original.name)
    if backup.exists():
        raise Review('Já existe uma cópia com o mesmo nome. Confira a pasta de backups.')
    before=backups.digest(original)
    expected=backups.digest(updated)
    replace=ctypes.WinDLL('kernel32',use_last_error=True).ReplaceFileW
    replace.argtypes=(wt.LPCWSTR,wt.LPCWSTR,wt.LPCWSTR,wt.DWORD,wt.LPVOID,wt.LPVOID)
    replace.restype=wt.BOOL
    if status_file(original)!=fingerprint or not updated.stat().st_size:
        raise Review('O original mudou ou a cópia está vazia. Confira antes de repetir.')
    if not replace(str(original),str(updated),str(backup),0,None,None):
        raise ctypes.WinError(ctypes.get_last_error())
    if backups.digest(original)!=expected or backups.digest(backup)!=before:
        raise Review('Gravação incerta. Confira o arquivo .xls e o backup antes de repetir.')
    return dict(name=backup.name,sha=before)


def check_cell(wb, rule):
    if not rule:
        return
    if not re.fullmatch('[A-Za-z]{1,3}[1-9][0-9]{0,6}', rule['cell']):
        raise Review('Verifique o endereço da célula de controle.')
    cell = wb.Worksheets.Item(rule['sheet']).Range(rule['cell'])
    value = cell.Value
    if rule['kind'] == 'today':
        if isinstance(value, datetime):
            day = value.date()
        elif isinstance(value, (int, float)):
            day = (date(1904, 1, 1) if wb.Date1904 else date(1899, 12, 30)) + timedelta(days=int(value))
        else:
            day = None
            for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
                try:
                    day = datetime.strptime(str(value).strip(), fmt).date()
                    break
                except ValueError:
                    continue
        if day != date.today():
            raise Review('A data na célula de controle não é a de hoje. Verifique a fonte.')
    elif str(cell.Text).strip() != rule['expected'].strip():
        raise Review('O texto exibido na célula de controle é diferente do esperado.')


def refresh(excel, book, step):
    queries, pivots, linked, direct = [], [], set(), []
    for sheet in items(book.Worksheets):
        seen = []
        for query in items(sheet.QueryTables):
            seen.append(query._oleobj_)
            queries.append(query)
        for table in items(sheet.ListObjects):
            if table.SourceType in (0, 3):
                query = table.QueryTable
                if query._oleobj_ not in seen:
                    seen.append(query._oleobj_)
                    queries.append(query)
        pivots.extend(items(sheet.PivotTables()))
    for query in queries:
        try:
            linked.add(query.WorkbookConnection.Name)
        except Exception:
            # Consultas de texto antigas podem não expor uma conexão.
            if query.QueryType not in (4, 6):
                raise Review('Não foi possível identificar a conexão da consulta.')
    for conn in items(book.Connections):
        if conn.Name in linked:
            continue
        if conn.Type not in (1, 2):
            raise Review('Há uma conexão sem confirmação automática. Verifique o modelo de dados no Excel.')
        direct.append(conn.OLEDBConnection if conn.Type == 1 else conn.ODBCConnection)
    for i in (1, 2):
        step(f'Consultas {i}/2')
        for q in queries:
            orig = q.BackgroundQuery
            try:
                if orig:
                    q.BackgroundQuery=False
                if not q.Refresh(False) or q.Refreshing or q.FetchedRowOverflow:
                    raise Review('A consulta não retornou um resultado completo.')
                # Alguns provedores retornam True mesmo quando restou só o cabeçalho.
                result=q.ResultRange
                if result is None or excel.WorksheetFunction.CountA(result)==0:
                    raise Review('A consulta não trouxe dados. Confira a fonte antes de salvar.')
            finally:
                if orig:
                    q.BackgroundQuery=True
        for conn in direct:
            original = conn.BackgroundQuery
            try:
                if original:
                    conn.BackgroundQuery = False
                conn.Refresh()
                if conn.Refreshing:
                    raise Review('Uma consulta continua em segundo plano.')
            finally:
                if original:
                    conn.BackgroundQuery = True
        excel.CalculateUntilAsyncQueriesDone()
        for sheet in items(book.Worksheets):
            for table in items(sheet.ListObjects):
                if table.SourceType in (0,3):
                    body=table.DataBodyRange
                    if body is None or excel.WorksheetFunction.CountA(body)==0:
                        raise Review('A tabela consultada voltou vazia. Verifique a fonte antes de salvar.')
        step(f'Tabelas e cálculo {i}/2')
        for pivot in pivots:
            if not pivot.RefreshTable():
                raise Review('O Excel não confirmou uma tabela dinâmica.')
        excel.CalculateUntilAsyncQueriesDone()
        excel.CalculateFull()
        while excel.CalculationState != 0:
            time.sleep(0.15)
    return len(queries)+len(direct), len(pivots)


def run_one(job, emit):
    import win32com.client
    import win32process
    import win32api
    import win32file
    import win32con
    import pywintypes
    path = Path(job['path'])
    app = book = None
    scratch = None
    stage = 'Verificando arquivo'
    saved = closing_error = False
    outcome = ('review', 'Não foi possível confirmar a atualização.')

    def step(name):
        nonlocal stage
        stage = name
        emit('stage', name)
    def verify_source():
        if job.get('expectedSource'):
            try:
                if os.path.samefile(job['watch'],path):
                    raise Review('A fonte aponta para a própria planilha. Escolha outro arquivo.')
                if source_stamp(job['watch'])==job['expectedSource']:
                    return
            except (OSError,ValueError):
                pass
            raise Review('A fonte mudou ou ficou indisponível. Confira os dados e reative a agenda após um teste.')
    try:
        step(stage)
        verify_source()
        if path.name.startswith('~$') or path.suffix.lower() not in ('.xlsx','.xlsb','.xlsm','.xls'):
            raise Review('Formato de arquivo não permitido.')
        fingerprint = status_file(path)
        if win32api.GetFileAttributes(str(path)) & win32con.FILE_ATTRIBUTE_READONLY:
            raise Review('O arquivo é somente leitura. Verifique as permissões.')
        # O Excel altera bytes de controle ao abrir arquivos BIFF, mesmo ao fechar sem salvar.
        # Editar uma cópia na mesma pasta mantém o original intacto se a consulta falhar.
        if path.suffix.lower()=='.xls':
            win32file.CreateFile(str(path),win32con.GENERIC_READ|win32con.GENERIC_WRITE,0,
                                 None,win32con.OPEN_EXISTING,0,None).Close()
            with tempfile.NamedTemporaryFile(dir=path.parent,prefix='~PF-',suffix='.xls',delete=False) as f:
                scratch=Path(f.name)
            shutil.copyfile(path,scratch)
        step('Iniciando Excel')
        before = set(win32process.EnumProcesses())
        app = win32com.client.DispatchEx('Excel.Application')
        pid = win32process.GetWindowThreadProcessId(app.Hwnd)[1]
        if pid in before or app.Visible or app.Workbooks.Count:
            app = None
            raise Review('Não foi possível reservar uma instância isolada do Excel.')
        emit('pid', pid)
        app.DisplayAlerts = False
        app.EnableEvents = False
        app.AskToUpdateLinks = False
        step('Abrindo')
        security = app.AutomationSecurity
        try:
            app.AutomationSecurity = 3
            book = app.Workbooks.Open(Filename=str(scratch or path), UpdateLinks=0, ReadOnly=False,
                Password='', WriteResPassword='', IgnoreReadOnlyRecommended=True, Notify=False,
                AddToMru=False)
        finally:
            app.AutomationSecurity = security
        if book.ReadOnly:
            raise Busy('O Excel abriu em modo somente leitura. Feche o arquivo em uso.')
        if book.Excel4MacroSheets.Count or book.Excel4IntlMacroSheets.Count:
            raise Review('O arquivo inclui macros antigas do Excel. Confira manualmente.')
        if book.MultiUserEditing:
            raise Review('Pasta com compartilhamento legado. Atualize manualmente.')
        if book.LinkSources(1):
            raise Review('Há vínculos externos de fórmulas. Confira as fontes no Excel antes de gravar.')
        step('Identificando consultas')
        n, m = refresh(app, book, step)
        step('Validando')
        check_cell(book, job.get('rule'))
        if book.ReadOnly or status_file(path) != fingerprint:
            raise Review('O arquivo mudou durante a atualização. Compare as versões antes de repetir.')
        if job.get('backup') and not scratch:
            step('Criando cópia de segurança')
            try:
                snapshot=backups.archive(path)
            except ValueError as exc:
                raise Review(str(exc)) from exc
            if status_file(path) != fingerprint:
                raise Review('O arquivo mudou durante a cópia de segurança.')
            emit('backup',snapshot)
        verify_source()
        step('Salvando')
        book.Save()
        if not book.Saved or path.stat().st_size <= 0:
            raise Review('Gravação não confirmada. Confira o arquivo antes de repetir.')
        if scratch:
            book.Close(SaveChanges=False)
            book=None
            if status_file(path)!=fingerprint or not scratch.stat().st_size:
                raise Review('O original mudou antes da gravação. Confira os dados.')
            verify_source()
            # Após iniciar a substituição, a cópia pode ser o único arquivo recuperável.
            updated=scratch
            scratch=None
            try:
                emit('backup',replace_xls(path,updated,fingerprint))
            except OSError as exc:
                raise Review('Gravação incerta do .xls. Confira o original, a pasta de backups e a cópia ~PF- antes de repetir.') from exc
        saved = True
        emit('stamp',list(status_file(path)[:2]))
        outcome = ('ok',f'Salva após duas rodadas. Consultas ou conexões: {n}. Tabelas dinâmicas: {m}.' if n+m else
                   'Cálculo concluído e arquivo salvo. Sem consultas ou tabelas dinâmicas.')
    except Review as exc:
        outcome = ('review',str(exc))
    except Busy as exc:
        outcome = ('busy',str(exc))
    except (OSError,pywintypes.error,pywintypes.com_error) as exc:
        if stage=='Salvando':
            outcome=('review','Gravação incerta. Abra a planilha e confira antes de tentar de novo.')
        elif stage=='Verificando arquivo' and (getattr(exc,'winerror',None) in (32,33,53,64,67,121,1231,1232) or
                (str(path).startswith('\\\\') and isinstance(exc,FileNotFoundError))):
            outcome=('busy','Arquivo ocupado ou rede indisponível. Confira a conexão.')
        elif stage=='Abrindo':
            outcome=('review','O Excel não abriu a planilha. Confira senha, bloqueio e permissões.')
        elif stage.startswith('Consultas'):
            outcome=('review','Falha de consulta. Confira as fontes e as credenciais em Dados no Excel.')
        elif stage=='Verificando arquivo':
            outcome=('review','Arquivo não encontrado ou sem acesso. Confira a pasta e as permissões.')
        elif stage=='Iniciando Excel':
            outcome=('review','Verifique se o Excel está instalado e ativado.')
        else:
            outcome=('review',f'Falha em {stage}. Confira a etapa no Excel antes de repetir.')
    except Exception as exc:
        outcome=('review', f'Não foi possível concluir a etapa {stage} ({type(exc).__name__}).')
    finally:
        if book is not None:
            try:
                book.Close(SaveChanges=False)
            except Exception:
                closing_error=True
            book=None
        if app is not None:
            try:
                app.Quit()
            except Exception:
                closing_error=True
            app=None
        gc.collect()
        if scratch:
            try:
                scratch.unlink(missing_ok=True)
            except OSError:
                outcome=('review','Verifique a cópia temporária ~PF- na pasta de origem.')
    if closing_error and saved:
        return ('review','A gravação foi confirmada, mas o Excel não fechou normalmente. Verifique a instância.')
    return outcome


def _worker(job, channel):
    import pythoncom
    pythoncom.CoInitialize()
    try:
        result=run_one(job, lambda kind,data: channel.send((kind,data)))
        channel.send(('result',result))
    finally:
        pythoncom.CoUninitialize()
        channel.close()


def execute(job, report, worker=_worker):
    import win32api, win32event, win32con, win32process
    ctx=mp.get_context('spawn')
    rx,tx=ctx.Pipe(duplex=False)
    child=ctx.Process(target=worker,args=(job,tx))
    handle=None
    child.start()
    tx.close()
    last=''
    deadline=time.monotonic()+job['timeout']
    try:
        while time.monotonic()<deadline:
            if not rx.poll(.15):
                if not child.is_alive():
                    break
                continue
            try:
                kind,payload=rx.recv()
            except EOFError:
                break
            if kind=='stage':
                last=payload
                report(payload)
            elif kind=='backup':
                job['snapshot']=payload
            elif kind=='stamp':
                job['saved_stamp']=payload
            elif kind=='pid':
                try:
                    handle=win32api.OpenProcess(win32con.SYNCHRONIZE|win32con.PROCESS_QUERY_INFORMATION|
                        win32con.PROCESS_VM_READ|win32con.PROCESS_TERMINATE,False,payload)
                    if Path(win32process.GetModuleFileNameEx(handle,0)).name.lower()!='excel.exe':
                        handle.Close()
                        handle=None
                except Exception:
                    if handle: handle.Close()
                    handle=None
            elif kind=='result':
                return payload
        if last=='Salvando':
            return 'review','Gravação incerta. Confira o arquivo e a instância do Excel antes de repetir.'
        if handle and win32event.WaitForSingleObject(handle,0)==win32con.WAIT_TIMEOUT:
            win32api.TerminateProcess(handle,1)
        return 'review','Tempo limite ou processo interrompido. Confira o Excel e as fontes de dados.'
    finally:
        rx.close()
        child.join(1)
        if child.is_alive():
            child.terminate()
            child.join(2)
        if handle:
            handle.Close()
