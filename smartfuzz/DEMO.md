# SmartFuzz — Live Demo

```
conda activate smartfuzz
cd C:\security-project\smartfuzz
```

## 1. Kaynak kod (zafiyetleri göster)

```
type target\vuln_parser.c
```

## 2. Derle

```
gcc -O0 -g -fno-stack-protector -o target/vuln_parser.exe target/vuln_parser.c
```

Beklenen: sessiz çıktı (başarı).

## 3. Manuel crash kanıtı

```
python -c "import subprocess; r=subprocess.run(['target/vuln_parser.exe'],input=b'hello',capture_output=True); print('returncode:',r.returncode,'(0 = temiz cikis, crash yok)')"
```

Beklenen: `returncode: 0 (0 = temiz cikis, crash yok)`

```
python -c "import subprocess; r=subprocess.run(['target/vuln_parser.exe'],input=b'A'*256,capture_output=True); print('returncode:',r.returncode,'| hex:',hex(r.returncode & 0xFFFFFFFF),'| STATUS_ACCESS_VIOLATION = buffer overflow!')"
```

Beklenen: `returncode: 3221225477 | hex: 0xc0000005 | STATUS_ACCESS_VIOLATION = buffer overflow!`

## 4. Otomatik fuzzing (60 iterasyon, ~60 sn)

```
del /Q crashes\*.bin 2>nul
python main.py fuzz --target target/vuln_parser.exe --seeds seeds --json --iterations 60 --timeout 4.0 --crash-dir crashes --output report.html
```

Beklenen: 23 crash (14 CRITICAL, 9 MEDIUM).

> Hızlı mod (~30 sn): `python main.py fuzz --target target/vuln_parser.exe --seeds seeds --json --iterations 30 --timeout 4.0`

## 5. Crash'leri listele

```
dir crashes\*.bin
```

Beklenen: `crash_0001.bin` ... `crash_0023.bin`.

## 6. Bir crash'i tekrar oynat

```
python main.py replay --target target/vuln_parser.exe --testcase crashes/crash_0001.bin --timeout 5
```

Beklenen: `Crash reproduced: SIGSEGV (rc=3221225477)` / `Severity: CRITICAL`

## 7. HTML raporu aç

```
start report.html
```

---

GCC: `C:\Users\byzsy\anaconda3\envs\smartfuzz\Library\mingw-w64\bin\gcc.exe`
