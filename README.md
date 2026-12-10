<img width="1280" height="640" alt="banner" src="https://github.com/user-attachments/assets/e9d27392-9378-4f2a-8986-75191049eb6e" />


# Evitania Online Runtime Trainer

Two small Python runtime scripts for **Evitania Online** (Windows, IL2CPP x64).

**Game version:** `0.400.0` December 10, 2026

- `EvitaniaTrainer_Stats_GodDmg.py` - Godmode + `999Qa` damage
- `ts_item_amount_20m.py` - sets added item amount to `20,000,000`

> **Warning**
> Use at your own risk. These scripts patch game memory at runtime. Using them in online games may violate game rules or terms of service. You are responsible for any consequences.

## What this does

### `EvitaniaTrainer_Stats_GodDmg.py`

After the game is running, the script patches memory of the running process:

- **Godmode**: patches `PlayerCharacter.TakeDamage` so incoming damage becomes `0`.
- **Damage `999Qa`**: patches attack damage calculation to return a very high value (`999e15`):
  - `MagicAttack.GetDamage`
  - `PhysicalAttack.GetDamage`
  - `RealmAttack.GetDamage`
  - `EasterAttack.GetDamage`
  - `AttackSpec.ctor` value patch (covers spec-created attacks, including Flat/Percent)

### `ts_item_amount_20m.py`

Patches `PlayerInventoryService.ForceAdd(ItemDetail itemDetail)` at runtime:

- If the added item amount is in range `1..1000`, it is replaced with `20,000,000`.
- This affects the add/pickup flow handled by `ForceAdd`.

## Important notes

- **No game files are modified.**
- **Do not paste anything into game files.**
- The scripts patch only the **running game process memory**.
- Patches are temporary and disappear when the game closes.
- Scripts are version-sensitive (hardcoded offsets/bytes for **Evitania Online 0.400.0**). If the game updates, the script may show a bytes mismatch and will not patch.
- Run the script **after every game restart**.

## Requirements

- Windows 10/11 x64
- Evitania Online `0.400.0`
- Python 3.10+ (64-bit recommended) installed on the PC
- No third-party Python packages required (`pymem` is **not** needed)

### How to install Python (if needed)

1. Download Python from https://www.python.org/downloads/windows/
2. Run the installer.
3. Enable **"Add python.exe to PATH"**.
4. Finish installation.
5. Open Command Prompt and check:

```bat
python --version
```

## How to use

### 1. Start the game

Launch **Evitania Online** and wait until your character is loaded in-game.

### 2. Run the script

Open Command Prompt or PowerShell in the folder with the scripts.

For Godmode + 999Qa damage:

```bat
python EvitaniaTrainer_Stats_GodDmg.py
```

For item amount 20,000,000:

```bat
python ts_item_amount_20m.py
```

### 3. Wait for confirmation

The script will:

- wait for `EvitaniaOnline.exe`
- find `GameAssembly.dll`
- verify expected bytes
- apply patches
- print `[OK]` / `[FAIL]` status

If everything is OK, you can close the script window after it finishes.

## Recommended run method (Windows)

Create a `.bat` file next to the script (optional):

`EvitaniaTrainer_Stats_GodDmg.bat`

```bat
@echo off
setlocal
cd /d "%~dp0"
python -B "%~dp0EvitaniaTrainer_Stats_GodDmg.py"
pause
```

Run it as Administrator (right click -> **Run as administrator**) if you get access/memory errors.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'pymem'`**  
  You are running an old version of the script. Use the current version from this repository (no `pymem` required).

- **`[FAIL] ... prolog mismatch` / `Unexpected bytes at ...`**  
  Your game version does not match `0.400.0` (or the script is already patched / differs). Restart the game and make sure the game version is `0.400.0`.

- **`Process not found`**  
  Start Evitania Online first.

- **`OpenProcess failed` / access denied / write error**  
  Run Command Prompt / `.bat` as Administrator. Close antivirus blocking if it interferes.

- **Nothing changes in game**  
  - Make sure all lines are `[OK]`.
  - Fully restart the game and run the script again.
  - Apply the script after loading into the game world.

- **Game updated**  
  After a game update, offsets/bytes must be updated for the new version.

## Files

- `EvitaniaTrainer_Stats_GodDmg.py` - runtime Godmode + 999Qa damage (ver 0.400.0)
- `ts_item_amount_20m.py` - runtime item amount patch (`20,000,000`, ver 0.400.0)
- `assets/banner.png` - repository banner image

## Disclaimer

This project is for educational/research purposes.  
No game assets or original game files are included.
