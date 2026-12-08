<img width="1280" height="640" alt="evitania-online-banner-pixel" src="https://github.com/user-attachments/assets/e2a996a5-e16a-4f00-94d2-92074a736f98" />


Two small Python runtime scripts for **Evitania Online** (Windows, IL2CPP x64).

- `EvitaniaTrainer_Stats_GodDmg.py` - Godmode + `999Qa` damage
- `ts_item_amount_20m.py` - Sets picked/added item amount to `20,000,000`

> **Warning**
> Use at your own risk. These scripts patch game memory at runtime. Using them in online games may violate game rules or terms of service. You are responsible for any consequences. PATCH 0.324.1
>
> ## Screenshots

| Godmode+Dmg | Item Amount 20M |
|---|---|
| <img width="1223" height="580" alt="{BC5303A7-8A9E-4FDB-BC40-EF49317F4D5A}" src="https://github.com/user-attachments/assets/380a2f09-db18-4a6e-8b40-a6e915e1d44d" />| <img width="431" height="246" alt="{60EAB45C-CB4C-4748-A381-B7C04EC0D8ED}" src="https://github.com/user-attachments/assets/a33ed459-ac05-4216-941e-c8407b5bd046" />|

## What this does

### `EvitaniaTrainer_Stats_GodDmg.py`

Applies runtime memory patches after the game is running:

- **Godmode**: patches `PlayerCharacter.TakeDamage` so incoming damage is set to `0` (the method still runs, which helps avoid breaking game logic).
- **Damage `999Qa`**: patches attack damage getters to return a very high value (`999e15` float):
  - `FlatAttack.GetDamage`
  - `MagicAttack.GetDamage`
  - `PhysicalAttack.GetDamage`
  - `RealmAttack.GetDamage`
  - `EasterAttack.GetDamage`

### `ts_item_amount_20m.py`

Patches `PlayerInventoryService.ForceAdd(ItemDetail itemDetail)` at runtime:

- If the added item amount is in range `1..1000`, it is replaced with `20,000,000`.
- This affects the add/pickup flow handled by `ForceAdd`.

## Important notes

- **No game files are modified.**
- **Do not paste anything into game files.**
- The scripts only patch the **running game process memory**.
- Patches are temporary and disappear when the game closes.
- Scripts are version-sensitive (hardcoded RVAs for a specific `GameAssembly.dll` build). If bytes do not match, the script will stop and show a mismatch.
- If the game updates, offsets may need to be updated.

## Requirements

- Windows
- Python 3.10+ (recommended)
- Evitania Online installed and runnable
- Ability to run Python scripts on your PC

No third-party Python packages are required (standard library only).

## How to use

### 1. Start the game

Launch **Evitania Online** and wait until you are in-game (or at least the game process/module is loaded).

### 2. Run a script

Open PowerShell / Command Prompt in this folder and run one of the scripts:

```powershell
python .\EvitaniaTrainer_Stats_GodDmg.py
```

or

```powershell
python .\ts_item_amount_20m.py
```

### 3. Wait for confirmation

The script will:

- wait for `EvitaniaOnline.exe`
- find `GameAssembly.dll`
- verify expected bytes
- apply patches
- print status (`OK` / `already patched` / mismatch)

Example:

```text
[*] Evitania Trainer (new) - Godmode + 999Qa damage
[*] Waiting for EvitaniaOnline.exe ...
[+] PID: 12345
[+] GameAssembly.dll base: 0x7FFC...
[+] ...
[+] All patches applied.
[*] Done. You can close this window.
```

## Troubleshooting

- **`bytes mismatch (game version differs?)`**  
  The game version does not match the offsets/bytes expected by the script. Do not force-patch. Update RVAs/bytes for your game build.

- **Access denied / cannot read or write process memory**  
  Try running the terminal as Administrator. Also make sure antivirus is not blocking the script.

- **Nothing changes in game**  
  - Make sure the script printed `All patches applied`.
  - Restart the game and run the script again.
  - For damage, test in a normal combat context (some modes may use different logic).

- **Game behavior becomes unstable**  
  Close the game and restart it (memory patches are not permanent).

## Files

- `EvitaniaTrainer_Stats_GodDmg.py` - runtime Godmode + 999Qa damage
- `ts_item_amount_20m.py` - runtime item amount patch (`20,000,000`)


## Disclaimer

This project is for educational/research purposes.  
No game assets or original game files are included.

## Support

If you'd like to support my work: https://www.donationalerts.com/r/lottawotta (USD / EUR / RUB)
