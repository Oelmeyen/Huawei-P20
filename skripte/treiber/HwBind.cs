using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

public static class HwBind
{
    [StructLayout(LayoutKind.Sequential)]
    public struct SP_DEVINFO_DATA { public uint cbSize; public Guid ClassGuid; public uint DevInst; public IntPtr Reserved; }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct SP_DRVINFO_DATA
    {
        public uint cbSize; public uint DriverType; public UIntPtr Reserved;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)] public string Description;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)] public string MfgName;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)] public string ProviderName;
        public long DriverDate; public ulong DriverVersion;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct SP_DEVINSTALL_PARAMS
    {
        public uint cbSize; public uint Flags; public uint FlagsEx; public IntPtr hwndParent;
        public IntPtr InstallMsgHandler; public IntPtr InstallMsgHandlerContext; public IntPtr FileQueue;
        public UIntPtr ClassInstallReserved; public uint Reserved;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string DriverPath;
    }

    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr SetupDiGetClassDevsW(IntPtr guid, string enumerator, IntPtr hwnd, uint flags);
    [DllImport("setupapi.dll", SetLastError = true)]
    static extern bool SetupDiEnumDeviceInfo(IntPtr h, uint i, ref SP_DEVINFO_DATA d);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetupDiGetDeviceInstanceIdW(IntPtr h, ref SP_DEVINFO_DATA d, StringBuilder s, uint n, out uint need);
    [DllImport("setupapi.dll", SetLastError = true)]
    static extern bool SetupDiDestroyDeviceInfoList(IntPtr h);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetupDiGetDeviceInstallParamsW(IntPtr h, ref SP_DEVINFO_DATA d, ref SP_DEVINSTALL_PARAMS p);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetupDiSetDeviceInstallParamsW(IntPtr h, ref SP_DEVINFO_DATA d, ref SP_DEVINSTALL_PARAMS p);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetupDiSetDeviceRegistryPropertyW(IntPtr h, ref SP_DEVINFO_DATA d, uint prop, byte[] buf, uint len);
    [DllImport("setupapi.dll", SetLastError = true)]
    static extern bool SetupDiBuildDriverInfoList(IntPtr h, ref SP_DEVINFO_DATA d, uint type);
    [DllImport("setupapi.dll", SetLastError = true)]
    static extern bool SetupDiDestroyDriverInfoList(IntPtr h, ref SP_DEVINFO_DATA d, uint type);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool SetupDiEnumDriverInfoW(IntPtr h, ref SP_DEVINFO_DATA d, uint type, uint i, ref SP_DRVINFO_DATA v);
    [DllImport("newdev.dll", SetLastError = true)]
    static extern bool DiInstallDevice(IntPtr hwnd, IntPtr h, ref SP_DEVINFO_DATA d, ref SP_DRVINFO_DATA v, uint flags, out bool reboot);

    const uint DIGCF_PRESENT = 2, DIGCF_ALLCLASSES = 4, SPDIT_CLASSDRIVER = 1, SPDRP_CLASSGUID = 8;
    const uint DI_ENUMSINGLEINF = 0x00010000, DI_FLAGSEX_ALLOWEXCLUDEDDRVS = 0x00000800;

    static Exception Err(string what) { int e = Marshal.GetLastWin32Error(); return new Exception(what + ": 0x" + e.ToString("X8") + " " + new Win32Exception(e).Message); }

    public static string Sizes()
    {
        return Marshal.SizeOf(typeof(SP_DEVINFO_DATA)) + " " + Marshal.SizeOf(typeof(SP_DRVINFO_DATA)) + " " + Marshal.SizeOf(typeof(SP_DEVINSTALL_PARAMS));
    }

    static bool FindModel(IntPtr h, ref SP_DEVINFO_DATA d, string model, List<string> seen, out SP_DRVINFO_DATA hit)
    {
        hit = new SP_DRVINFO_DATA();
        if (!SetupDiBuildDriverInfoList(h, ref d, SPDIT_CLASSDRIVER)) throw Err("SetupDiBuildDriverInfoList");
        for (uint i = 0; ; i++)
        {
            SP_DRVINFO_DATA v = new SP_DRVINFO_DATA();
            v.cbSize = (uint)Marshal.SizeOf(typeof(SP_DRVINFO_DATA));
            if (!SetupDiEnumDriverInfoW(h, ref d, SPDIT_CLASSDRIVER, i, ref v)) break;
            if (!seen.Contains(v.Description)) seen.Add(v.Description);
            if (string.Equals(v.Description, model, StringComparison.OrdinalIgnoreCase)) { hit = v; return true; }
        }
        SetupDiDestroyDriverInfoList(h, ref d, SPDIT_CLASSDRIVER);
        return false;
    }

    // Weist genau einem vorhandenen USB-Geraet ein Modell aus genau einer INF zu.
    public static string Bind(string idPart, string infPath, string model, string classGuid)
    {
        IntPtr h = SetupDiGetClassDevsW(IntPtr.Zero, "USB", IntPtr.Zero, DIGCF_PRESENT | DIGCF_ALLCLASSES);
        if (h == new IntPtr(-1)) throw Err("SetupDiGetClassDevs");
        try
        {
            for (uint i = 0; ; i++)
            {
                SP_DEVINFO_DATA d = new SP_DEVINFO_DATA();
                d.cbSize = (uint)Marshal.SizeOf(typeof(SP_DEVINFO_DATA));
                if (!SetupDiEnumDeviceInfo(h, i, ref d)) break;
                StringBuilder id = new StringBuilder(512); uint need;
                if (!SetupDiGetDeviceInstanceIdW(h, ref d, id, 512, out need)) continue;
                if (id.ToString().IndexOf(idPart, StringComparison.OrdinalIgnoreCase) < 0) continue;

                SP_DEVINSTALL_PARAMS p = new SP_DEVINSTALL_PARAMS();
                p.cbSize = (uint)Marshal.SizeOf(typeof(SP_DEVINSTALL_PARAMS));
                if (!SetupDiGetDeviceInstallParamsW(h, ref d, ref p)) throw Err("GetDeviceInstallParams");
                p.Flags |= DI_ENUMSINGLEINF; p.FlagsEx |= DI_FLAGSEX_ALLOWEXCLUDEDDRVS; p.DriverPath = infPath;
                if (!SetupDiSetDeviceInstallParamsW(h, ref d, ref p)) throw Err("SetDeviceInstallParams");

                List<string> seen = new List<string>(); SP_DRVINFO_DATA v;
                if (!FindModel(h, ref d, model, seen, out v))
                {
                    byte[] g = Encoding.Unicode.GetBytes(classGuid + "\0");
                    if (!SetupDiSetDeviceRegistryPropertyW(h, ref d, SPDRP_CLASSGUID, g, (uint)g.Length)) throw Err("ClassGuid setzen");
                    if (!FindModel(h, ref d, model, seen, out v))
                        throw new Exception("Modell '" + model + "' nicht in der Liste. Gesehen: " + string.Join(" / ", seen.ToArray()));
                }
                bool reboot;
                if (!DiInstallDevice(IntPtr.Zero, h, ref d, ref v, 0, out reboot)) throw Err("DiInstallDevice");
                return id + " -> " + v.Description + (reboot ? " (Neustart noetig)" : "");
            }
            throw new Exception("Kein Geraet mit " + idPart + " vorhanden");
        }
        finally { SetupDiDestroyDeviceInfoList(h); }
    }
}
