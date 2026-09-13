using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

// 自解压启动器：exe 尾部拼接了 zip 载荷，首次运行解到 %LOCALAPPDATA%，
// 之后直接启动（不重复解压）。
// 编译目标 .NET Framework 4.x / C# 5，故不使用字符串插值等新语法。
static class Launcher
{
    const string MAGIC = "NMSEDCN1";
    const int TRAILER = 24;                      // offset(8) + length(8) + magic(8)
    const string APP_NAME = "NMSSaveEditor-CN";

    [STAThread]
    static int Main(string[] args)
    {
        try
        {
            string self = Assembly.GetEntryAssembly().Location;
            long offset, length;
            if (!ReadTrailer(self, out offset, out length))
                return Fail("安装包损坏：找不到载荷信息。");

            string root = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                APP_NAME);
            string stamp = Path.Combine(root, ".payload-" + length.ToString());

            if (!File.Exists(stamp))
            {
                // 载荷变了（版本更新）就重新解压
                if (Directory.Exists(root))
                {
                    try { Directory.Delete(root, true); }
                    catch { /* 有文件被占用时忽略，下面会覆盖 */ }
                }
                Directory.CreateDirectory(root);
                Extract(self, offset, length, root);
                File.WriteAllText(stamp, DateTime.Now.ToString("s"));
            }

            string java = Path.Combine(root, Path.Combine("runtime", Path.Combine("bin", "javaw.exe")));
            string jar = Path.Combine(root, Path.Combine("app", "NMSSaveEditor-CN.jar"));
            string appDir = Path.Combine(root, "app");

            if (!File.Exists(java) || !File.Exists(jar))
                return Fail("解压结果不完整，请删除后重试：\n" + root);

            string extra = args.Length > 0 ? " " + Join(args) : "";
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = java;
            psi.Arguments = "-jar \"" + jar + "\"" + extra;
            psi.WorkingDirectory = appDir;
            psi.UseShellExecute = false;
            Process.Start(psi);
            return 0;
        }
        catch (Exception ex)
        {
            return Fail(ex.Message);
        }
    }

    static string Join(string[] a)
    {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < a.Length; i++)
        {
            if (i > 0) sb.Append(' ');
            sb.Append('"').Append(a[i].Replace("\"", "\\\"")).Append('"');
        }
        return sb.ToString();
    }

    static bool ReadTrailer(string path, out long offset, out long length)
    {
        offset = 0; length = 0;
        using (FileStream fs = File.OpenRead(path))
        {
            if (fs.Length < TRAILER) return false;
            fs.Seek(-TRAILER, SeekOrigin.End);
            byte[] b = new byte[TRAILER];
            if (fs.Read(b, 0, TRAILER) != TRAILER) return false;
            offset = BitConverter.ToInt64(b, 0);
            length = BitConverter.ToInt64(b, 8);
            string magic = Encoding.ASCII.GetString(b, 16, 8);
            if (magic != MAGIC) return false;
            if (offset < 0 || length <= 0) return false;
            if (offset + length > fs.Length - TRAILER) return false;
            return true;
        }
    }

    static void Extract(string path, long offset, long length, string dest)
    {
        using (FileStream fs = File.OpenRead(path))
        using (SubStream sub = new SubStream(fs, offset, length))
        using (ZipArchive zip = new ZipArchive(sub, ZipArchiveMode.Read))
        {
            foreach (ZipArchiveEntry e in zip.Entries)
            {
                string target = Path.Combine(dest, e.FullName.Replace('/', Path.DirectorySeparatorChar));
                if (e.FullName.EndsWith("/"))
                {
                    Directory.CreateDirectory(target);
                    continue;
                }
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                using (Stream src = e.Open())
                using (FileStream dst = File.Create(target))
                    src.CopyTo(dst, 65536);
            }
        }
    }

    static int Fail(string msg)
    {
        MessageBox.Show(msg, "无人深空存档编辑器 - 启动失败",
                        MessageBoxButtons.OK, MessageBoxIcon.Error);
        return 1;
    }

    // ZipArchive 要求可定位的流，而载荷只是 exe 的一段，故包一层
    class SubStream : Stream
    {
        readonly Stream baseStream;
        readonly long start, len;
        long pos;

        public SubStream(Stream s, long off, long length)
        {
            baseStream = s; start = off; len = length; pos = 0;
            baseStream.Seek(start, SeekOrigin.Begin);
        }
        public override bool CanRead { get { return true; } }
        public override bool CanSeek { get { return true; } }
        public override bool CanWrite { get { return false; } }
        public override long Length { get { return len; } }
        public override long Position
        {
            get { return pos; }
            set { pos = value; baseStream.Seek(start + pos, SeekOrigin.Begin); }
        }
        public override int Read(byte[] buffer, int offset, int count)
        {
            long remain = len - pos;
            if (remain <= 0) return 0;
            if (count > remain) count = (int)remain;
            baseStream.Seek(start + pos, SeekOrigin.Begin);
            int n = baseStream.Read(buffer, offset, count);
            if (n > 0) pos += n;
            return n;
        }
        public override long Seek(long offset, SeekOrigin origin)
        {
            long p = origin == SeekOrigin.Begin ? offset
                   : origin == SeekOrigin.Current ? pos + offset : len + offset;
            Position = p;
            return pos;
        }
        public override void Flush() { }
        public override void SetLength(long value) { throw new NotSupportedException(); }
        public override void Write(byte[] b, int o, int c) { throw new NotSupportedException(); }
    }
}
