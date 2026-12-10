import time, struct, ctypes
import ctypes.wintypes as wt

PROCESS = "EvitaniaOnline.exe"
MODULE = "GameAssembly.dll"

SIMPLE_PATCHES = [
    {
        "name": "Godmode (PlayerCharacter.TakeDamage)",
        "rva": 0x97AEE0,
        "checks": [
            (0x00, bytes.fromhex("48 83 EC 38 80 3D")),
            (0x0B, bytes.fromhex("0F 29 74 24 20 0F 28 F1")),
        ],
        "writes": [
            (0x10, bytes.fromhex("0F 57 F6")),
        ],
    },
    {
        "name": "MagicAttack.GetDamage = 999Qa",
        "rva": 0xD9BEF0,
        "checks": [(0x00, bytes.fromhex("48 89 5C 24 08 57 48 83 EC 30"))],
        "writes": [(0x00, bytes.fromhex("B8 93 D2 5D 5D 66 0F 6E C0 C3"))],
    },
    {
        "name": "PhysicalAttack.GetDamage = 999Qa",
        "rva": 0xD9C2E0,
        "checks": [(0x00, bytes.fromhex("48 89 5C 24 08 57 48 83 EC 30"))],
        "writes": [(0x00, bytes.fromhex("B8 93 D2 5D 5D 66 0F 6E C0 C3"))],
    },
    {
        "name": "RealmAttack.GetDamage = 999Qa",
        "rva": 0xB433C0,
        "checks": [(0x00, bytes.fromhex("48 89 5C 24 08 57 48 83 EC 30"))],
        "writes": [(0x00, bytes.fromhex("B8 93 D2 5D 5D 66 0F 6E C0 C3"))],
    },
    {
        "name": "EasterAttack.GetDamage = 999Qa",
        "rva": 0xD8D4D0,
        "checks": [(0x00, bytes.fromhex("48 89 5C 24 08 57 48 83 EC 30"))],
        "writes": [(0x00, bytes.fromhex("B8 93 D2 5D 5D 66 0F 6E C0 C3"))],
    },
]

CTOR_RVA = 0xD898D0
CTOR_STORE_OFF = 0x1E
CTOR_ORIG = bytes.fromhex("F3 0F 11 77 14")
CTOR_CHECKS = [
    (0x00, bytes.fromhex("48 89 5C 24 08 57 48 83 EC 30")),
    (0x1E, CTOR_ORIG),
]

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_EXECUTE_READWRITE = 0x40

class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wt.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]

class MODULEENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("th32ModuleID", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("GlblcntUsage", wt.DWORD),
        ("ProccntUsage", wt.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wt.DWORD),
        ("hModule", wt.HMODULE),
        ("szModule", ctypes.c_char * 256),
        ("szExePath", ctypes.c_char * 260),
    ]

kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE
kernel32.Process32First.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
kernel32.Process32First.restype = wt.BOOL
kernel32.Process32Next.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
kernel32.Process32Next.restype = wt.BOOL
kernel32.Module32First.argtypes = [wt.HANDLE, ctypes.POINTER(MODULEENTRY32)]
kernel32.Module32First.restype = wt.BOOL
kernel32.Module32Next.argtypes = [wt.HANDLE, ctypes.POINTER(MODULEENTRY32)]
kernel32.Module32Next.restype = wt.BOOL
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.ReadProcessMemory.restype = wt.BOOL
kernel32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.WriteProcessMemory.restype = wt.BOOL
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL
kernel32.VirtualAllocEx.restype = ctypes.c_void_p
kernel32.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]

def get_pid(name):
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == wt.HANDLE(-1).value:
        return None
    try:
        pe = PROCESSENTRY32()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
        if not kernel32.Process32First(snap, ctypes.byref(pe)):
            return None
        while True:
            exe = pe.szExeFile.decode(errors="ignore").lower()
            if exe == name.lower():
                return pe.th32ProcessID
            if not kernel32.Process32Next(snap, ctypes.byref(pe)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)

def get_module_base(pid, mod_name):
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snap == wt.HANDLE(-1).value:
        return None
    try:
        me = MODULEENTRY32()
        me.dwSize = ctypes.sizeof(MODULEENTRY32)
        if not kernel32.Module32First(snap, ctypes.byref(me)):
            return None
        while True:
            name = me.szModule.decode(errors="ignore").lower()
            if name == mod_name.lower():
                return ctypes.cast(me.modBaseAddr, ctypes.c_void_p).value
            if not kernel32.Module32Next(snap, ctypes.byref(me)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)

def wait_for_process(name, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        pid = get_pid(name)
        if pid:
            return pid
        time.sleep(1)
    return None

def rpm(hproc, addr, size):
    buf = (ctypes.c_ubyte * size)()
    read = ctypes.c_size_t(0)
    ok = kernel32.ReadProcessMemory(hproc, ctypes.c_void_p(addr), ctypes.byref(buf), size, ctypes.byref(read))
    if not ok or read.value != size:
        raise ctypes.WinError(ctypes.get_last_error())
    return bytes(buf)

def wpm(hproc, addr, data):
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    written = ctypes.c_size_t(0)
    ok = kernel32.WriteProcessMemory(hproc, ctypes.c_void_p(addr), ctypes.byref(buf), len(data), ctypes.byref(written))
    if not ok or written.value != len(data):
        raise ctypes.WinError(ctypes.get_last_error())

def alloc_near(hproc, target, size=0x100):
    for delta in range(0x10000, 0x70000000, 0x10000):
        for sign in (1, -1):
            addr = target + sign * delta
            if addr < 0x10000 or addr > 0x7FFFFFFFFFFF:
                continue
            res = kernel32.VirtualAllocEx(hproc, ctypes.c_void_p(addr), size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE)
            if res:
                return int(res)
    res = kernel32.VirtualAllocEx(hproc, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE)
    return int(res) if res else 0

def main():
    print("Evitania GodMode + 999Qa Damage (game ver 0.400.0)")
    print("Waiting for process...")
    pid = wait_for_process(PROCESS, 120)
    if not pid:
        print("Process not found.")
        return 1
    access = PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION
    hproc = kernel32.OpenProcess(access, False, pid)
    if not hproc:
        print("OpenProcess failed.")
        return 1
    print(f"Attached: PID {pid}")
    try:
        base = None
        for _ in range(60):
            base = get_module_base(pid, MODULE)
            if base:
                break
            time.sleep(1)
        if not base:
            print("GameAssembly.dll not found.")
            return 1
        print(f"GameAssembly.dll base: {hex(base)}")

        ok = 0
        total = len(SIMPLE_PATCHES) + 1

        for p in SIMPLE_PATCHES:
            addr = base + p["rva"]
            try:
                cur = rpm(hproc, addr, 0x40)
            except Exception as e:
                print(f"[FAIL] {p['name']}: read error: {e}")
                continue
            bad = False
            for off, expected in p["checks"]:
                if cur[off:off+len(expected)] != expected:
                    print(f"[FAIL] {p['name']}: prolog mismatch at +{hex(off)}")
                    print(f"       expected: {expected.hex(' ').upper()}")
                    print(f"       got:      {cur[off:off+len(expected)].hex(' ').upper()}")
                    bad = True
                    break
            if bad:
                continue
            try:
                for off, data in p["writes"]:
                    wpm(hproc, addr + off, data)
                print(f"[OK]   {p['name']}")
                ok += 1
            except Exception as e:
                print(f"[FAIL] {p['name']}: write error: {e}")

        name = "AttackSpec.ctor Value=999Qa (all spec attacks)"
        addr = base + CTOR_RVA
        try:
            cur = rpm(hproc, addr, 0x40)
            bad = False
            for off, expected in CTOR_CHECKS:
                if cur[off:off+len(expected)] != expected:
                    print(f"[FAIL] {name}: prolog mismatch at +{hex(off)}")
                    print(f"       expected: {expected.hex(' ').upper()}")
                    print(f"       got:      {cur[off:off+len(expected)].hex(' ').upper()}")
                    bad = True
                    break
            if not bad:
                patch_site = addr + CTOR_STORE_OFF
                cave = b"\xC7\x47\x14\x93\xD2\x5D\x5D"
                cave_addr = alloc_near(hproc, patch_site, 0x20)
                if not cave_addr:
                    print(f"[FAIL] {name}: alloc failed")
                else:
                    back = (patch_site + 5) - (cave_addr + len(cave) + 5)
                    cave_full = cave + b"\xE9" + struct.pack("<i", back)
                    wpm(hproc, cave_addr, cave_full)
                    rel = cave_addr - (patch_site + 5)
                    jmp = b"\xE9" + struct.pack("<i", rel)
                    wpm(hproc, patch_site, jmp)
                    print(f"[OK]   {name}")
                    ok += 1
        except Exception as e:
            print(f"[FAIL] {name}: {e}")

        print(f"Done: {ok}/{total} patches applied.")
        if ok != total:
            print("If game was updated or patches already applied, restart the game and run again.")
        else:
            print("Godmode and 999Qa damage are active.")
        return 0 if ok == total else 2
    finally:
        kernel32.CloseHandle(hproc)

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(1)

