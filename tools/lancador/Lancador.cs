using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Windows.Forms;

// Entradas da pasta distribuída. O aplicativo e a Demo continuam nos pacotes de downloads.
internal static class Lancador
{
    const string Titulo = "AtualizaPF";
    static readonly string Raiz = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Pasta = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),
                                                "Programs", Titulo);

    static Process Abrir(string arquivo)
    {
        return Process.Start(new ProcessStartInfo(arquivo) {
            WorkingDirectory = Path.GetDirectoryName(arquivo),
            UseShellExecute = false
        });
    }

    static FileStream Pacote(string nome, string esperado)
    {
        string arquivo = Path.Combine(Raiz, "downloads", nome);
        if (!File.Exists(arquivo))
            throw new InvalidDataException("Extraia o ZIP inteiro antes de abrir este arquivo. Mantenha a pasta downloads ao lado dos quatro executáveis.");
        var dados = File.OpenRead(arquivo);
        try {
            using (var sha = SHA256.Create()) {
                string hash = BitConverter.ToString(sha.ComputeHash(dados)).Replace("-", "");
                if (!String.Equals(hash, esperado, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("O pacote não corresponde à versão esperada. Baixe e extraia novamente a pasta completa.");
            }
            dados.Position = 0;
            return dados;
        }
        catch {
            dados.Dispose();
            throw;
        }
    }

    static int Instalar()
    {
        using (var pacote = Pacote(Versao.Instalador, Versao.HashInstalador))
        using (var processo = Abrir(pacote.Name)) {
            return 0;
        }
    }

    static int Demo()
    {
        using (var pacote = Pacote(Versao.Demo, Versao.HashDemo))
        using (var zip = new ZipArchive(pacote, ZipArchiveMode.Read)) {
            var item = zip.GetEntry("AtualizaPF-Demo.exe");
            if (item == null)
                throw new InvalidDataException("O ZIP da demonstração está incompleto.");
            string pasta = Path.Combine(Path.GetTempPath(), "AtualizaPF-Demo-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(pasta);
            string arquivo = Path.Combine(pasta, item.Name);
            try {
                using (var origem = item.Open())
                using (var destino = new FileStream(arquivo, FileMode.CreateNew, FileAccess.Write))
                    origem.CopyTo(destino);
                using (var processo = Abrir(arquivo)) {
                    processo.WaitForExit();
                    return processo.ExitCode;
                }
            }
            finally {
                try {
                    File.Delete(arquivo);
                    Directory.Delete(pasta, false);
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }

    static int Iniciar()
    {
        string app = Path.Combine(Pasta, "AtualizaPF.exe");
        if (File.Exists(app)) {
            using (Abrir(app)) return 0;
        }
        var resposta = MessageBox.Show("O AtualizaPF ainda não foi instalado nesta conta.\n\nQuer instalar agora?",
            Titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Question);
        return resposta == DialogResult.Yes ? Instalar() : 0;
    }

    static int Desinstalar()
    {
        string pasta = Path.Combine(Pasta, "uninstall");
        if (File.Exists(Path.Combine(Pasta, "AtualizaPF.version")) && Directory.Exists(pasta)) {
            string[] opcoes = Directory.GetFiles(pasta, "unins???.exe", SearchOption.TopDirectoryOnly);
            if (opcoes.Length == 1 && File.Exists(Path.ChangeExtension(opcoes[0], ".dat"))) {
                using (Abrir(opcoes[0])) return 0;
            }
        }
        MessageBox.Show("Não encontrei uma instalação do AtualizaPF nesta conta. Se você usa a versão portátil, não precisa desinstalá-la.\n\nEm caso de dúvida, confira os aplicativos instalados nas Configurações do Windows.",
            Titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
        return 0;
    }

    [STAThread]
    static int Main()
    {
        try {
#if INSTALAR
            return Instalar();
#elif DEMO
            return Demo();
#elif DESINSTALAR
            return Desinstalar();
#else
            return Iniciar();
#endif
        }
        catch (Exception erro) {
            MessageBox.Show(erro.Message, Titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }
}
