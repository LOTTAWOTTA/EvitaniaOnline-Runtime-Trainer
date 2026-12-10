<img width="1280" height="640" alt="banner" src="https://github.com/user-attachments/assets/1ffb7aa9-0105-454a-a665-4db10810c520" />


# Evitania Online Runtime Trainer

Two small Python runtime scripts for **Evitania Online** (Windows, IL2CPP x64).

**Game version:** `0.400.0`  
**Author:** LOTTAWOTTA

- `EvitaniaTrainer_Stats_GodDmg.py` - Godmode + `999Qa` damage
- `ts_item_amount_20m.py` - sets added item amount to `20,000,000`

> **Warning**
> Use at your own risk. These scripts patch game memory at runtime. Using them in online games may violate game rules or terms of service. You are responsible for any consequences.

## What this does

### `EvitaniaTrainer_Stats_GodDmg.py`

After the game is running, the script patches memory of the running process:

- **Godmode**: incoming damage becomes `0`.
- **Damage `999Qa`**: attack damage becomes a very high value.
<img width="1223" height="580" alt="{BC5303A7-8A9E-4FDB-BC40-EF49317F4D5A}" src="https://github.com/user-attachments/assets/33206e1f-80e2-488c-b6c8-26690ec55580" />
Ver 0.324.1 MAX tower level

### `ts_item_amount_20m.py`

- When you receive/add items in amount `1..1000`, the amount becomes `20,000,000`.
 <img width="437" height="332" alt="{6F21DFEF-4609-432A-A4FB-34AE1418E2FC}" src="https://github.com/user-attachments/assets/9e22377e-a238-4797-8d1f-d7204e5fddb3" />


## Important

- **No game files are modified.**
- **Do not paste anything into game files.**
- The scripts patch only the **running game process memory**.
- After you close the game, the effect is gone.
- Run the script **again after every game restart**.
- This version is made for **Evitania Online 0.400.0**. If the game updates, the script may show a mismatch and will not apply the patch.

## Requirements

- Windows 10/11 (64-bit)
- Evitania Online `0.400.0`
- Python 3.10+ (64-bit)

No extra Python packages are needed (`pymem` is not needed).

## Step-by-step (just run)

### Step 1. Install Python (one time)

1. Open https://www.python.org/downloads/windows/
2. Download Python 3.10+ (64-bit).
3. Run the installer.
4. **Check the box:** `Add python.exe to PATH`.
5. Click **Install Now**.
6. After installation, press `Win + R`, type `cmd`, press Enter, then run:
   ```bat
   python --version
   ```
   If you see a Python version (for example `Python 3.12.x`) - Python is installed correctly.

### Step 2. Download the files

Put these files in one folder (for example on Desktop in `EvitaniaTrainer`):

- `EvitaniaTrainer_Stats_GodDmg.py`
- `ts_item_amount_20m.py`
- `EvitaniaTrainer_Stats_GodDmg.bat` (optional, for easier launch)

### Step 3. Start the game

1. Launch **Evitania Online**.
2. Log in and load into the game world with your character.

### Step 4. Run the trainer

#### Option A (easiest): use `.bat`

1. Right-click `EvitaniaTrainer_Stats_GodDmg.bat`
2. Click **Run as administrator**
3. Wait for the window to show `[OK]` lines and `Done`

#### Option B: run manually

1. Open the folder with scripts.
2. Hold `Shift` and right-click empty space in the folder -> **Open PowerShell window here** (or open Command Prompt in that folder).
3. Run:

```bat
python EvitaniaTrainer_Stats_GodDmg.py
```

If you get an access/memory error, close the window and run Command Prompt/PowerShell as Administrator, then run the command again.

### Step 5. Run item amount script (optional)

When the game is running, run:

```bat
python ts_item_amount_20m.py
```

This script waits for the game process and applies the item amount patch.

## What a successful result looks like

For `EvitaniaTrainer_Stats_GodDmg.py` you should see lines like:

```text
Evitania GodMode + 999Qa Damage (game ver 0.400.0)
Waiting for process...
Attached: PID ...
GameAssembly.dll base: ...
[OK]   Godmode (PlayerCharacter.TakeDamage)
[OK]   MagicAttack.GetDamage = 999Qa
[OK]   PhysicalAttack.GetDamage = 999Qa
[OK]   RealmAttack.GetDamage = 999Qa
[OK]   EasterAttack.GetDamage = 999Qa
[OK]   AttackSpec.ctor Value=999Qa (all spec attacks)
Done: 6/6 patches applied.
Godmode and 999Qa damage are active.
```

If you see all `[OK]` lines, it worked.

## If something does not work

### `python` is not recognized
Python is not installed or PATH was not added.
- Install Python again and make sure `Add python.exe to PATH` is checked.
- Then close and reopen CMD/PowerShell.

### `Process not found`
The game is not running.
- Start Evitania Online first, load into the game, then run the script.

### `OpenProcess failed` / access denied / write error
Not enough permissions.
- Run `.bat` or CMD/PowerShell as **Administrator**.
- If antivirus blocks it, allow the script (it uses process memory access).

### `[FAIL] ... prolog mismatch` / `Unexpected bytes ...`
The script does not match your game build.
- Make sure your game version is **0.400.0**.
- Fully restart the game and run the script again.
- If the game was updated to a newer version, this script version will not work until updated.

### It worked before, but not after restart
This is normal.
- Memory patches reset when the game closes.
- Run the script again after each game launch.

## Files

- `EvitaniaTrainer_Stats_GodDmg.py` - Godmode + 999Qa damage (ver 0.400.0)
- `ts_item_amount_20m.py` - item amount patch (`20,000,000`, ver 0.400.0)
- `EvitaniaTrainer_Stats_GodDmg.bat` - optional launcher for Windows
- `assets/banner.png` - banner image

## Disclaimer

This project is for educational/research purposes.  
No game assets or original game files are included.
