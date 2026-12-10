import ctypes
import ctypes.wintypes as wt
import struct
import time
import sys

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_ALL_ACCESS = PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION

MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_EXECUTE_READWRITE = 0x40

TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010

TARGET_AMOUNT = 20_000_000
MIN_AMOUNT = 1
MAX_AMOUNT = 1000
FORCEADD_RVA = 0x86CF60

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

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


def get_pid(name: str):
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
    finally:
        kernel32.CloseHandle(snap)
    return None


def get_module_base(pid: int, module_name: str):
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snap == wt.HANDLE(-1).value:
        return None
    try:
        me = MODULEENTRY32()
        me.dwSize = ctypes.sizeof(MODULEENTRY32)
        if not kernel32.Module32First(snap, ctypes.byref(me)):
            return None
        while True:
            mod = me.szModule.decode(errors="ignore").lower()
            if mod == module_name.lower():
                return ctypes.cast(me.modBaseAddr, ctypes.c_void_p).value
            if not kernel32.Module32Next(snap, ctypes.byref(me)):
                break
    finally:
        kernel32.CloseHandle(snap)
    return None


def rpm(hproc, addr, size):
    buf = (ctypes.c_ubyte * size)()
    read = ctypes.c_size_t(0)
    if not kernel32.ReadProcessMemory(hproc, ctypes.c_void_p(addr), buf, size, ctypes.byref(read)):
        raise ctypes.WinError(ctypes.get_last_error())
    return bytes(buf[: read.value])


def wpm(hproc, addr, data: bytes):
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    written = ctypes.c_size_t(0)
    if not kernel32.WriteProcessMemory(hproc, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(written)):
        raise ctypes.WinError(ctypes.get_last_error())
    return written.value


def alloc_near(hproc, target_addr, size=0x1000):
    kernel32.VirtualAllocEx.restype = ctypes.c_void_p
    kernel32.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
    step = 0x10000
    for i in range(1, 0x7FFF):
        for sign in (1, -1):
            addr = target_addr + sign * i * step
            if addr <= 0x10000:
                continue
            res = kernel32.VirtualAllocEx(hproc, ctypes.c_void_p(addr), size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE)
            if res:
                return res
    res = kernel32.VirtualAllocEx(hproc, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE)
    if not res:
        raise ctypes.WinError(ctypes.get_last_error())
    return res


def rel32(src_next, dst):
    disp = dst - src_next
    if disp < -2**31 or disp > 2**31 - 1:
        raise ValueError(f"rel32 out of range: {disp}")
    return struct.pack("<i", disp)


def build_patch(cave_addr, func_addr):
    orig = bytes.fromhex("48 89 5C 24 08 57 48 83 EC 20 80 3D F8 40 23 05 00 48 8B FA 48 8B D9 75 13 48 8D 0D C0 DC F0 04")
    assert len(orig) == 32

    cmp_target = (func_addr + 0x11) + 0x0513336A
    lea_target = (func_addr + 0x20) + 0x04DEAFB8

    cave = bytearray()
    cave += b"\x48\x89\xD0"
    cave += b"\x48\x85\xC0"
    jz_pos = len(cave)
    cave += b"\x74\x00"
    cave += b"\x48\x8B\x42\x18"
    cave += b"\x48\x83\xF8\x01"
    jl_pos = len(cave)
    cave += b"\x7C\x00"
    cave += b"\x48\x3D" + struct.pack("<i", MAX_AMOUNT)
    jg_pos = len(cave)
    cave += b"\x7F\x00"
    cave += b"\x48\xC7\x42\x18" + struct.pack("<i", TARGET_AMOUNT)

    skip = len(cave)

    def set_jcc(pos, target):
        rel = target - (pos + 2)
        if not (-128 <= rel <= 127):
            raise ValueError("short jump out of range")
        cave[pos + 1] = rel & 0xFF

    set_jcc(jz_pos, skip)
    set_jcc(jl_pos, skip)
    set_jcc(jg_pos, skip)

    cave += bytes.fromhex("48 89 5C 24 08")
    cave += b"\x57"
    cave += bytes.fromhex("48 83 EC 20")

    cmp_insn_addr = cave_addr + len(cave)
    cmp_next = cmp_insn_addr + 7
    cmp_disp = cmp_target - cmp_next
    cave += b"\x80\x3D" + struct.pack("<i", cmp_disp) + b"\x00"

    cave += bytes.fromhex("48 8B FA")
    cave += bytes.fromhex("48 8B D9")

    jmp_jne_target = func_addr + 0x2C

    jne_pos = len(cave)
    cave += b"\x75\x00"

    lea_insn_addr = cave_addr + len(cave)
    lea_next_cave = lea_insn_addr + 7
    lea_disp = lea_target - lea_next_cave
    cave += b"\x48\x8D\x0D" + struct.pack("<i", lea_disp)

    jmp_back_pos = cave_addr + len(cave)
    back_target = func_addr + 0x20
    cave += b"\xE9" + rel32(jmp_back_pos + 5, back_target)

    jne_stub = len(cave)
    set_jcc(jne_pos, jne_stub)
    jmp_stub_pos = cave_addr + len(cave)
    cave += b"\xE9" + rel32(jmp_stub_pos + 5, jmp_jne_target)

    return bytes(cave), orig


def main():
    print("[*] Waiting for EvitaniaOnline.exe ...")
    pid = None
    while pid is None:
        pid = get_pid("EvitaniaOnline.exe")
        if pid is None:
            time.sleep(1)
    print(f"[+] PID: {pid}")

    hproc = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if not hproc:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        base = None
        while base is None:
            base = get_module_base(pid, "GameAssembly.dll")
            if base is None:
                time.sleep(1)
        print(f"[+] GameAssembly.dll base: 0x{base:X}")

        func_addr = base + FORCEADD_RVA
        print(f"[+] ForceAdd target: 0x{func_addr:X}")

        original = rpm(hproc, func_addr, 32)
        expected = bytes.fromhex("48 89 5C 24 08 57 48 83 EC 20 80 3D F8 40 23 05 00 48 8B FA 48 8B D9 75 13 48 8D 0D C0 DC F0 04")
        if original != expected:
            print("[-] Unexpected bytes at ForceAdd. Game version may differ.")
            print("    Expected:", expected.hex(" "))
            print("    Actual:  ", original.hex(" "))
            return 1

        cave_addr = alloc_near(hproc, func_addr)
        print(f"[+] Cave: 0x{cave_addr:X}")

        cave_bytes, _ = build_patch(cave_addr, func_addr)
        wpm(hproc, cave_addr, cave_bytes)

        jmp = b"\xE9" + rel32(func_addr + 5, cave_addr)
        patch = jmp + b"\x90" * (32 - len(jmp))
        wpm(hproc, func_addr, patch)

        print(f"[+] Patched. Item amounts 1..{MAX_AMOUNT} will become {TARGET_AMOUNT:,} on ForceAdd.")
        print("[*] Done. You can close this window.")
        return 0
    finally:
        kernel32.CloseHandle(hproc)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(1)
    except Exception as e:
        print(f"[!] Error: {e}")
        raise SystemExit(1)
