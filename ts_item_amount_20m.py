import ctypes
import ctypes.wintypes as wt
import struct
import time
import sys

# Evitania Online (IL2CPP) - PlayerInventoryService.ForceAdd(ItemDetail itemDetail)
# RVA from dump.cs: 0x860B60 (VA 0x180860B60)
# ItemDetail.Amount offset: 0x18
# Behavior: if Amount is 1..1000, replace with 20_000_000 (first/add calls affected)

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
FORCEADD_RVA = 0x860B60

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
    # Try to allocate within +-2GB for rel32 jumps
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
    # fallback anywhere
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
    # Original bytes at ForceAdd prologue (32 bytes)
    # 0:  48 89 5C 24 08          mov [rsp+8], rbx
    # 5:  57                      push rdi
    # 6:  48 83 EC 20             sub rsp, 20h
    # A:  80 3D 6A 33 13 05 00    cmp byte ptr [rip+0x0513336A], 0
    # 11: 48 8B FA                mov rdi, rdx
    # 14: 48 8B D9                mov rbx, rcx
    # 17: 75 13                   jne +0x13 -> 0x2C
    # 19: 48 8D 0D B8 AF DE 04    lea rcx, [rip+0x04DEAFB8]
    orig = bytes.fromhex("48 89 5C 24 08 57 48 83 EC 20 80 3D 6A 33 13 05 00 48 8B FA 48 8B D9 75 13 48 8D 0D B8 AF DE 04")
    assert len(orig) == 32

    # Targets for RIP-relative instructions in original
    cmp_target = (func_addr + 0x11) + 0x0513336A  # next after cmp is 0x11
    lea_target = (func_addr + 0x20) + 0x04DEAFB8  # next after lea is 0x20

    cave = bytearray()

    # Save regs we may clobber? we only use rax and flags; rax is volatile.
    # if (rdx == 0) skip
    # mov rax, rdx
    cave += b"\x48\x89\xD0"          # mov rax, rdx
    cave += b"\x48\x85\xC0"          # test rax, rax
    jz_pos = len(cave)
    cave += b"\x74\x00"               # jz skip (patch later)

    # mov rax, [rdx+0x18]  (Amount)
    cave += b"\x48\x8B\x42\x18"      # mov rax, [rdx+0x18]
    # if rax < 1 skip
    cave += b"\x48\x83\xF8\x01"      # cmp rax, 1
    jl_pos = len(cave)
    cave += b"\x7C\x00"               # jl skip
    # if rax > 1000 skip
    cave += b"\x48\x3D" + struct.pack("<i", MAX_AMOUNT)  # cmp rax, 1000
    jg_pos = len(cave)
    cave += b"\x7F\x00"               # jg skip

    # mov qword ptr [rdx+0x18], TARGET_AMOUNT
    cave += b"\x48\xC7\x42\x18" + struct.pack("<i", TARGET_AMOUNT)  # mov qword [rdx+0x18], imm32

    skip = len(cave)
    # patch jumps
    def set_jcc(pos, target):
        rel = target - (pos + 2)
        if not (-128 <= rel <= 127):
            raise ValueError("short jump out of range")
        cave[pos + 1] = rel & 0xFF

    set_jcc(jz_pos, skip)
    set_jcc(jl_pos, skip)
    set_jcc(jg_pos, skip)

    # Emit original stolen instructions with fixed RIP-relative displacements
    # 48 89 5C 24 08
    cave += bytes.fromhex("48 89 5C 24 08")
    # 57
    cave += b"\x57"
    # 48 83 EC 20
    cave += bytes.fromhex("48 83 EC 20")

    # cmp byte ptr [rip+disp32], 0  (80 3D disp32 00)
    cmp_insn_addr = cave_addr + len(cave)
    cmp_next = cmp_insn_addr + 7
    cmp_disp = cmp_target - cmp_next
    cave += b"\x80\x3D" + struct.pack("<i", cmp_disp) + b"\x00"

    # 48 8B FA
    cave += bytes.fromhex("48 8B FA")
    # 48 8B D9
    cave += bytes.fromhex("48 8B D9")

    # 75 13 (jne) - keep short jump but target must be within cave; original target is func+0x2C
    # We'll reproduce: jne to local label that jmps to func+0x2C, else fallthrough to lea then jmp func+0x20? Wait
    # Original:
    # 17: 75 13      jne +0x13 -> 0x17+2+0x13 = 0x2C
    # 19: 48 8D 0D B8 AF DE 04   lea rcx,[rip+...]  (6 bytes) -> next 0x1F? wait let's compute carefully.
    # Let's compute offsets carefully.
    pass

    # Recompute carefully:
    # orig[0x00:0x05] = 48 89 5C 24 08
    # orig[0x05]      = 57
    # orig[0x06:0x0A] = 48 83 EC 20
    # orig[0x0A:0x11] = 80 3D 6A 33 13 05 00  (7 bytes)
    # orig[0x11:0x14] = 48 8B FA
    # orig[0x14:0x17] = 48 8B D9
    # orig[0x17:0x19] = 75 13
    # orig[0x19:0x20] = 48 8D 0D B8 AF DE 04 (7 bytes)
    # total 32 bytes
    # jne at 0x17: target = 0x19 + 0x13 = 0x2C (relative to func start)
    # lea at 0x19: rip after = 0x20, disp = 0x04DEAFB8 => target = func+0x20+0x04DEAFB8
    jmp_jne_target = func_addr + 0x2C
    lea_next = func_addr + 0x20

    # emit jne to a small trampoline inside cave
    jne_pos = len(cave)
    cave += b"\x75\x00"  # jne rel8 placeholder

    # lea rcx, [rip+disp32] fixed
    lea_insn_addr = cave_addr + len(cave)
    lea_next_cave = lea_insn_addr + 7
    lea_disp = lea_target - lea_next_cave
    cave += b"\x48\x8D\x0D" + struct.pack("<i", lea_disp)

    # jmp back to func+0x20 (after stolen bytes)
    jmp_back_pos = cave_addr + len(cave)
    back_target = func_addr + 0x20
    cave += b"\xE9" + rel32(jmp_back_pos + 5, back_target)

    # jne target stub: jmp to func+0x2C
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
        expected = bytes.fromhex("48 89 5C 24 08 57 48 83 EC 20 80 3D 6A 33 13 05 00 48 8B FA 48 8B D9 75 13 48 8D 0D B8 AF DE 04")
        if original != expected:
            print("[-] Unexpected bytes at ForceAdd. Game version may differ.")
            print("    Expected:", expected.hex(" "))
            print("    Actual:  ", original.hex(" "))
            return 1

        cave_addr = alloc_near(hproc, func_addr)
        print(f"[+] Cave: 0x{cave_addr:X}")

        cave_bytes, _ = build_patch(cave_addr, func_addr)
        wpm(hproc, cave_addr, cave_bytes)

        # jmp from func to cave, pad remaining with NOPs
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
