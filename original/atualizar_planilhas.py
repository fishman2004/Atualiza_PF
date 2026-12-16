"""
Atualiza planilhas Excel automaticamente (equivale a abrir, Dados > Atualizar Tudo
duas vezes, salvar e fechar).

Requisitos (Windows + Excel instalado):
    pip install pywin32

Ao executar, o programa abre uma janela para selecionar uma ou mais planilhas.
"""

import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import win32com.client

QTD_ATUALIZACOES = 2  # quantas vezes rodar o "Atualizar Tudo"
EXTENSOES = [".xlsx", ".xlsm", ".xlsb", ".xls"]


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


def atualizar_planilha(excel, caminho, ao_iniciar_atualizacao=None):
    wb = None
    try:
        wb = excel.Workbooks.Open(caminho)
        if wb.ReadOnly:
            wb.Close(SaveChanges=False)
            return False, "O arquivo abriu como somente leitura e não foi salvo."

        desativar_background(wb)

        for numero in range(1, QTD_ATUALIZACOES + 1):
            if ao_iniciar_atualizacao:
                ao_iniciar_atualizacao(numero, QTD_ATUALIZACOES)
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
        return True, "Atualizada e salva."

    except Exception as e:
        mensagem = str(e)
        if wb is not None:
            try:
                wb.Close(SaveChanges=False)
            except Exception as close_error:
                mensagem += f"\nTambém ocorreu erro ao fechar a planilha: {close_error}"
        return False, mensagem


class AtualizadorApp:
    def __init__(self, root):
        self.root = root
        self.caminhos = []

        root.title("Atualizador de planilhas Excel")
        root.geometry("780x460")
        root.minsize(620, 340)

        conteudo = ttk.Frame(root, padding=12)
        conteudo.pack(fill="both", expand=True)
        conteudo.columnconfigure(0, weight=1)
        conteudo.rowconfigure(1, weight=1)

        ttk.Label(
            conteudo,
            text=(
                "Adicione planilhas de uma ou mais pastas. "
                "Você pode selecionar vários arquivos em cada janela."
            ),
            wraplength=740,
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        lista_frame = ttk.Frame(conteudo)
        lista_frame.grid(row=1, column=0, sticky="nsew")
        lista_frame.columnconfigure(0, weight=1)
        lista_frame.rowconfigure(0, weight=1)

        self.lista = tk.Listbox(lista_frame, selectmode=tk.EXTENDED)
        self.lista.grid(row=0, column=0, sticky="nsew")
        barra = ttk.Scrollbar(lista_frame, orient="vertical", command=self.lista.yview)
        barra.grid(row=0, column=1, sticky="ns")
        self.lista.configure(yscrollcommand=barra.set)

        botoes = ttk.Frame(conteudo)
        botoes.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(
            botoes, text="Adicionar planilhas...", command=self.adicionar_planilhas
        ).pack(side="left")
        ttk.Button(
            botoes, text="Remover selecionadas", command=self.remover_selecionadas
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            botoes, text="Limpar lista", command=self.limpar_lista
        ).pack(side="left", padx=(8, 0))
        self.botao_atualizar = ttk.Button(
            botoes, text="Atualizar lista", command=self.atualizar_lista
        )
        self.botao_atualizar.pack(side="right")

        self.status = tk.StringVar(value="Nenhuma planilha selecionada.")
        ttk.Label(conteudo, textvariable=self.status).grid(
            row=3, column=0, sticky="w", pady=(8, 0)
        )

    def adicionar_planilhas(self):
        selecionadas = filedialog.askopenfilenames(
            parent=self.root,
            title="Selecione as planilhas para adicionar",
            filetypes=(
                ("Planilhas Excel", "*.xlsx *.xlsm *.xlsb *.xls"),
                ("Todos os arquivos", "*.*"),
            ),
        )

        existentes = {
            os.path.normcase(os.path.abspath(caminho)) for caminho in self.caminhos
        }
        adicionadas = 0
        for caminho in selecionadas:
            chave = os.path.normcase(os.path.abspath(caminho))
            if chave not in existentes:
                self.caminhos.append(caminho)
                self.lista.insert(tk.END, caminho)
                existentes.add(chave)
                adicionadas += 1

        if adicionadas:
            self.status.set(f"{len(self.caminhos)} planilha(s) na lista.")

    def remover_selecionadas(self):
        for indice in reversed(self.lista.curselection()):
            del self.caminhos[indice]
            self.lista.delete(indice)
        self.status.set(f"{len(self.caminhos)} planilha(s) na lista.")

    def limpar_lista(self):
        self.caminhos.clear()
        self.lista.delete(0, tk.END)
        self.status.set("Nenhuma planilha selecionada.")

    def atualizar_lista(self):
        if not self.caminhos:
            messagebox.showwarning(
                "Nenhuma planilha",
                "Adicione pelo menos uma planilha antes de iniciar.",
                parent=self.root,
            )
            return

        caminhos = self.caminhos[:]
        sucessos = 0
        falhas = []
        self.botao_atualizar.configure(state="disabled")
        try:
            for indice, caminho in enumerate(caminhos, start=1):
                nome = os.path.basename(caminho)
                self.status.set(f"Atualizando {indice}/{len(caminhos)}: {nome}")
                self.root.update_idletasks()
                try:
                    excel = win32com.client.DispatchEx("Excel.Application")
                    try:
                        excel.Visible = False
                        excel.DisplayAlerts = False

                        def mostrar_etapa(numero, total_etapas):
                            self.status.set(
                                f"Planilha {indice}/{len(caminhos)}: {nome} — "
                                f"Atualizar Tudo {numero}/{total_etapas}"
                            )
                            self.root.update_idletasks()

                        ok, detalhe = atualizar_planilha(
                            excel, caminho, mostrar_etapa
                        )
                    finally:
                        excel.Quit()
                except Exception as e:
                    ok, detalhe = False, str(e)

                if ok:
                    sucessos += 1
                else:
                    falhas.append(f"{caminho}\n  {detalhe}")
        finally:
            self.botao_atualizar.configure(state="normal")

        total = len(caminhos)
        self.limpar_lista()
        resumo = f"Atualizadas: {sucessos} de {total}."
        if falhas:
            resumo += "\n\nFalhas:\n" + "\n\n".join(falhas)
            self.status.set(f"Atualizadas: {sucessos} de {total}; há falhas.")
            messagebox.showwarning(
                "Atualização concluída com problemas", resumo, parent=self.root
            )
        else:
            self.status.set(resumo)
            messagebox.showinfo("Atualização concluída", resumo, parent=self.root)


if __name__ == "__main__":
    root = tk.Tk()
    AtualizadorApp(root)
    root.mainloop()
    sys.exit(0)
