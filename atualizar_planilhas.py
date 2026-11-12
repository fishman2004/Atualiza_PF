"""
Atualiza planilhas Excel automaticamente (equivale a abrir, Dados > Atualizar Tudo
duas vezes, salvar e fechar).

Requisitos (Windows + Excel instalado):
    pip install pywin32

Ao executar, o programa solicita a pasta e o nome da planilha.
"""

import os
import sys
import time

import win32com.client

QTD_ATUALIZACOES = 2  # quantas vezes rodar o "Atualizar Tudo"
EXTENSOES = [".xlsx", ".xlsm", ".xlsb", ".xls"]


def localizar_arquivo(pasta, nome):
    """Retorna o caminho completo do arquivo, testando as extensões comuns."""
    caminho = os.path.join(pasta, nome)
    if os.path.isfile(caminho):
        return caminho
    for ext in EXTENSOES:
        candidato = caminho + ext
        if os.path.isfile(candidato):
            return candidato
    return None


def aguardar_consultas(excel):
    """Espera consultas/conexões em segundo plano terminarem."""
    try:
        excel.CalculateUntilAsyncQueriesDone()
    except Exception:
        time.sleep(5)


def desativar_background(wb):
    """Faz as conexões atualizarem de forma síncrona (espera terminar)."""
    for conn in wb.Connections:
        for tipo in ("OLEDBConnection", "ODBCConnection"):
            try:
                getattr(conn, tipo).BackgroundQuery = False
            except Exception:
                pass


def atualizar_planilha(excel, caminho):
    print(f"\n>>> Abrindo: {caminho}")
    wb = excel.Workbooks.Open(caminho)

    try:
        if wb.ReadOnly:
            print("   [AVISO] Arquivo aberto como SOMENTE LEITURA (alguém está "
                  "usando?). Não será possível salvar.")
            wb.Close(SaveChanges=False)
            return False

        desativar_background(wb)

        for i in range(1, QTD_ATUALIZACOES + 1):
            print(f"   Atualizando ({i}/{QTD_ATUALIZACOES})...")
            wb.RefreshAll()
            aguardar_consultas(excel)

            # Garante também a atualização explícita das tabelas dinâmicas
            for ws in wb.Worksheets:
                try:
                    for pt in ws.PivotTables():
                        pt.RefreshTable()
                except Exception:
                    pass
            aguardar_consultas(excel)

        wb.Save()
        wb.Close(SaveChanges=False)
        print("   [OK] Atualizada e salva.")
        return True

    except Exception as e:
        print(f"   [ERRO] {e}")
        try:
            wb.Close(SaveChanges=False)
        except Exception:
            pass
        return False


def perguntar_se_atualiza_outra():
    while True:
        resposta = input("\nDeseja atualizar outra planilha? (S/N): ").strip().lower()
        if resposta in ("s", "sim"):
            return True
        if resposta in ("n", "não", "nao"):
            return False
        print("Digite S para sim ou N para não.")


def main():
    falhas = 0
    print("Atualizador de planilhas Excel")

    while True:
        pasta = input("\nCaminho da pasta onde está a planilha: ").strip().strip('"')
        nome = input("Nome do arquivo (com ou sem extensão): ").strip().strip('"')
        ok = False

        if not pasta or not nome:
            print("\n[ERRO] Informe o caminho da pasta e o nome do arquivo.")
        else:
            caminho = localizar_arquivo(pasta, nome)
            if not caminho:
                print(f"\n[NÃO ENCONTRADA] {os.path.join(pasta, nome)}")
            else:
                try:
                    excel = win32com.client.DispatchEx("Excel.Application")
                    try:
                        excel.Visible = False
                        excel.DisplayAlerts = False
                        ok = atualizar_planilha(excel, caminho)
                    finally:
                        excel.Quit()
                except Exception as e:
                    print(f"\n[ERRO] Não foi possível atualizar a planilha: {e}")

        if ok:
            print("\nConcluído: planilha atualizada.")
        else:
            print("\nConcluído: houve um problema nesta tentativa.")
            falhas += 1

        if not perguntar_se_atualiza_outra():
            break

    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
