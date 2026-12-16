# คู่มือบริหารสองเรโป: cats-next กับ repo อบรม

**สถานะของคู่มือ:** ขั้นตอนในคู่มือนี้ใช้ได้ และซ้อมกับ repo ทดลองชั่วคราวด้วยไฟล์สังเคราะห์แล้ว (สร้าง snapshot, ตรวจชื่อ repo กับ manifest ก่อน commit แรก, smoke ก่อนและหลังสร้าง Dataset, sync ที่ลบไฟล์และตัด path ออกจาก allowlist, คงโมดูลทีม, revert, นำกลับเฉพาะ PR ที่อนุมัติ, อัปเดต manifest หลังติด tag, ติด tag แจกจาก rc ล่าสุดที่ผ่าน, ทีม merge อัปเดต). คู่มือไม่บันทึกสถานะการแจกจริง: รุ่นที่แจกและ commit ต้นทางดูจาก annotation ของ tag, ทะเบียน `snapshot-manifest.json` บน `main` และ `CHANGELOG.md` ของ repo อบรม. คำสั่งใช้ Git/GitHub CLI มาตรฐานกับสคริปต์ที่มีอยู่แล้วในโปรเจกต์ (`scripts\setup.bat`, `scripts\check-environment.bat`, `scripts\start.bat`, pytest). ไฟล์ที่ใช้สร้างชุดอบรมอยู่ใน repo หลัก: allowlist `training/snapshot-allowlist.txt`, เอกสารฉบับอบรม `training/docs/`, ไฟล์ตั้งต้นของ repo อบรม `training/root-files/`, เครื่องมือติดตั้งแพ็กเกจ Dataset `scripts/dataset_package.py` และตัวสร้าง Dataset สังเคราะห์ `scripts/create_synthetic_dataset.py` (สำหรับ tests และกรณีสำรอง)

คู่มือนี้เป็นคู่มือปฏิบัติหลักของการอบรมและถูกคัดไปไว้ใน repo อบรมด้วย จึงลิงก์เฉพาะไฟล์ที่อยู่ในชุดอบรม; เอกสารที่มีเฉพาะใน repo หลักเขียนเป็นชื่อไฟล์พร้อมป้าย (เฉพาะ repo หลัก): `docs/github-workflow.md` ยังใช้กับงานใน repo หลัก และ `docs/workshop-windows-runbook.md` ใช้สำหรับเตรียม Dataset และตรวจรับเครื่อง Windows

## 0. คำศัพท์และค่าตัวอย่าง

| คำ | ความหมาย |
|---|---|
| **repo หลัก** | `Thichaz/cats-next` แหล่งโค้ดกลาง; งานทุกชิ้นที่จะอยู่ต่อหลังอบรมต้องรวมที่นี่ผ่าน PR |
| **repo อบรม** | private repo ใหม่ที่ประวัติเริ่มจาก snapshot คัดกรองแล้ว. ชื่อจริงคือ `Thichaz/cats-next-training` ซึ่งคำสั่งที่ทีมรัน (§2.7, §7.1) ใช้ชื่อนี้. ขั้นสร้าง repo และ manifest ของ Integration Lead (§2.4–§2.6, §4, §9) ยังใช้ชื่อตัวอย่าง `example-org/cats-next-training` เพื่อแสดงรูปแบบ; ชื่อจริงใส่ใน manifest ตอนคัดชุดแรก (§2.4) และตรวจกับ repo ที่สร้างก่อน commit แรก (§2.5) |
| **11 ทีม** | ทีมอบรม `team-01` … `team-10` และทีมทดสอบ Windows `team-win` (ชื่อ branch prefix ตัวอย่าง) |
| **allowlist** | รายการ path ที่อนุญาตให้คัดจาก repo หลักไป repo อบรม (§2.3); ไฟล์ `training/snapshot-allowlist.txt` ใน repo หลัก — SHA-256 ของฉบับที่ใช้บันทึกใน annotation ของแต่ละ tag |
| **tag ชุดอบรม** | tag แบบ annotated ใน repo อบรม: `training-v1.0.0-rc.1` (ชุดทดลอง Windows), `training-v1.0.0` (ชุดแจก), `training-v1.0.1` (แก้ด่วน), `training-v1.1.0` (ปรับปรุงทั่วไป). **annotation ของ tag คือบันทึกต้นทางที่ใช้อ้างอิง** (บรรทัด `main-commit:` และ `allowlist-sha256:`) |
| **แพ็กเกจ Dataset อบรม** | ไฟล์ `.zip` เดียวที่ผู้ถือข้อมูลอนุมัติ แนบเป็น **asset ของ private GitHub Release** ของ tag ใน repo อบรม (ไม่อยู่ใน Git commit) เป็น Dataset หลักของการอบรม. RC เป็น pre-release; final tag ชี้ commit เดียวกับ RC ที่ผ่าน Windows และ final Release แนบ ZIP ไฟล์เดิม (SHA-256 ตรง). ถ้า ZIP เปลี่ยนต้องออก RC ใหม่. Integration Lead ประกาศ Dataset ID และ SHA-256 ใน issue; ทีมติดตั้งตาม [รับและตรวจแพ็กเกจ](../training/docs/dataset-package.md). Dataset สังเคราะห์ใช้เฉพาะ automated tests และกรณีสำรอง |
| **manifest** | ทะเบียน `snapshot-manifest.json` บน `main` ของ repo อบรม จับคู่ commit repo หลัก → commit/tag repo อบรม; เพิ่มรายการ **หลัง** ติด tag (commit ที่ติด tag จึงไม่มีรายการของตัวเอง) (§2.6, §9); แม่แบบตั้งต้นคือ `training/root-files/snapshot-manifest.json` ใน repo หลัก |

SHA ในคู่มือเป็นตัวอย่างที่ตั้งใจให้ดูไม่เหมือนจริง เช่น `1111111111111111111111111111111111111111`; ในคำสั่งใช้ตัวแทน `<MAIN_SHA>`, `<TRAINING_SHA>`, `<MERGE_SHA>` ซึ่งต้องแทนด้วยค่าจริงจาก `git rev-parse` ทุกครั้ง

**โฟลเดอร์ที่ใช้ในคำสั่ง** (ตัวอย่าง ปรับตามเครื่อง):

| ที่ | เครื่อง/เชลล์ | โฟลเดอร์ |
|---|---|---|
| **[หลัก]** | เครื่อง Integration Lead (macOS, Terminal) | `~/work/cats-next` — clone ของ repo หลัก |
| **[อบรม-IL]** | เครื่อง Integration Lead | `~/work/cats-next-training` — clone ของ repo อบรม |
| **[staging]** | เครื่อง Integration Lead | `~/work/snapshot-staging` — โฟลเดอร์ชั่วคราวสร้างชุดแรก |
| **[ทีม]** | เครื่องทีม Windows (Command Prompt) | `C:\work\cats-next-training` — clone ของ repo อบรม |

คำสั่ง macOS ใช้ได้ทั้ง zsh และ bash (ไม่พึ่งการแยกคำของตัวแปร); ต้องใช้ Git 2.25 ขึ้นไป (`--pathspec-from-file`) และ GitHub CLI (`gh`) สำหรับคำสั่งสร้าง repo/PR — หรือทำผ่านหน้าเว็บ GitHub แทนได้

## 1. หน้าที่และสิทธิ์

แนวทาง branch/PR ใช้ [GitHub Flow](https://docs.github.com/en/get-started/using-github/github-flow): `main` คือสิ่งที่ผ่าน review แล้วเสมอ, งานทุกชิ้นทำใน branch, ส่งผ่าน pull request, merge หลัง review แล้วลบ branch

| บทบาท | ใคร | ทำอะไร |
|---|---|---|
| ผู้กำกับโครงการ | ผู้ใช้ (เจ้าของบัญชี repo) | อนุมัติสร้าง repo อบรม รายชื่อผู้เข้าร่วม และ go/no-go วันแจก |
| Integration Lead | ตาม `docs/delivery-plan.md` (เฉพาะ repo หลัก) (ผู้ตรวจ/ผู้รวมงานปัจจุบัน) | **ผู้มีสิทธิ์ merge เพียงผู้เดียว** ทั้งสองเรโป; สร้าง snapshot, sync, tag, manifest; ตรวจ privacy |
| ผู้ตรวจร่วม | ผู้ช่วยที่ Integration Lead มอบหมาย (รอระบุชื่อ) | review PR ของทีมใน repo อบรมอย่างน้อย 1 คนก่อน merge |
| ทีม Windows (`team-win`) | รอระบุชื่อ | clone ชุดที่จะแจกบน Windows จริง, ทดสอบทุก rc และทุก tag แก้ด่วน |
| ทีม 01–10 | ผู้เข้าอบรม | ทำ branch ของทีมใน repo อบรม, ส่ง PR เข้า `main` ของ repo อบรม |
| ผู้รับผิดชอบข้อมูล | รอระบุชื่อ | ยืนยันความหมายตาราง/ฟิลด์ (`verified`) |
| ผู้สอบบัญชี | รอระบุชื่อ | ยืนยันกฎตรวจสอบและ expected result ของโมดูล |

กติกาที่ทุกคนรับทราบก่อนได้สิทธิ์:

- **ห้าม push ตรงเข้า `main`** ของทั้งสองเรโป, ห้าม force push, ห้ามลบหรือย้าย tag ที่แจกแล้ว. ทุกการเปลี่ยนแปลงเข้า `main` ผ่าน PR ที่ Integration Lead merge
- ตาม D07 แผนบัญชีปัจจุบันตั้ง branch protection ของ private repo ไม่ได้ ผู้มีสิทธิ์เขียนจึง push `main` ได้ทางเทคนิค; Integration Lead ตรวจ `git log --first-parent main` ของ repo อบรมทุกวัน และ revert ผ่าน PR หากพบ commit ที่ไม่ผ่าน PR. ถ้าย้ายไปบัญชี/Organization ที่ตั้ง ruleset ได้ ให้บังคับ PR, review และปิด force push/delete
- ทีมได้สิทธิ์เฉพาะ repo อบรม; **ไม่เชิญผู้เข้าอบรมเข้า repo หลัก**
- ทีมแก้เฉพาะโฟลเดอร์ของทีม (§5, §7) ไฟล์กลางแก้ได้เมื่อ Integration Lead อนุญาตใน issue

## 2. สร้างชุดแรก

ลำดับต้องเป็นไปตามนี้; ข้อใดไม่ผ่านให้หยุดและเลื่อนกำหนดตาม §10

### 2.1 ปิดงานค้างใน repo หลัก — [หลัก]

งานที่ยังไม่ commit หรือ PR/branch ที่เปิดอยู่ต้อง merge เข้า `main` หรือบันทึกว่าเลื่อนออกจากรอบนี้อย่างชัดเจน: ไฟล์ทุกไฟล์ใน allowlist ต้อง commit แล้ว เพราะ `git archive` คัดจาก commit เท่านั้น. **งาน UI ที่อนุมัติแล้วต้อง merge เข้า `main` ก่อนเลือก `<MAIN_SHA>`** — branch ที่ยังไม่ merge (เช่น งาน UI ใน worktree แยก) จะไม่อยู่ในชุดอบรม แม้จะผ่าน review แล้ว. หลังรวม UI ให้สร้าง staging และรัน smoke ใน §2.4 ใหม่ เพราะ smoke ตรวจข้อความบนหน้าเว็บ (ถ้า UI เปลี่ยนถ้อยคำ ต้องแก้ข้อความที่ smoke ตรวจในคู่มือนี้ใน PR เดียวกัน). จากนั้น:

```sh
cd ~/work/cats-next
git switch main
git pull --ff-only
git status --short            # ต้องว่าง
git branch -r --no-merged origin/main   # ทุก branch ที่แสดงต้องเป็นงานที่ตัดสินแล้วว่าเลื่อน (ไม่ใช่งานที่อนุมัติแต่ลืม merge)
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
git rev-parse HEAD            # จด <MAIN_SHA> ที่จะคัด
```

### 2.2 ตรวจไฟล์และข้อมูลอ่อนไหวใน repo หลัก — [หลัก]

```sh
# ไฟล์ข้อมูล/ผลลัพธ์ที่ Git track อยู่ (ต้องไม่พบ)
git ls-files | grep -iE '\.(dbf|fpt|cdx|dbc|sqlite3?|db|csv|xlsx?|zip|7z|bak|log)$|^local_data/|(^|/)\.env' || echo "ไม่พบ"
# token/ค่าสมมติ/พาธเครื่อง (ทุกบรรทัดที่พบต้องตรวจว่าเป็นตัวอย่างสังเคราะห์ใน tests หรือคำอธิบายรูปแบบ)
git grep -nIE 'TOK_[0-9a-f]{24}|PWD_[0-9a-f]{6}|ชื่อสมมติ_[0-9a-f]|/Users/[^/ ]+/|C:\\\\Users\\\\' <MAIN_SHA> -- . || echo "ไม่พบ"
# credential ที่อาจฝัง (อ่านทุกบรรทัดที่พบ)
git grep -nIiE '(password|passwd|secret|api[_-]?key|token)[[:space:]]*[:=][[:space:]]*["'"'"'][^"'"'"']{6,}' <MAIN_SHA> -- . || echo "ไม่พบ"
```

นอกจากนี้ Integration Lead อ่านเอกสารทุกไฟล์ใน allowlist ว่าไม่มีค่าแถว, ยอดรวมของข้อมูลจริงที่ไม่จำเป็นต่อผู้เข้าอบรม, ชื่อสหกรณ์/หน่วยงาน หรือพาธต้นทาง. ประวัติของ repo หลักไม่ถูกส่งต่อ (§2.4) จึงตรวจเฉพาะ tree ที่ `<MAIN_SHA>` ก็พอ

### 2.3 กำหนด allowlist — [หลัก]

allowlist อยู่ที่ `training/snapshot-allowlist.txt` ใน repo หลัก (หนึ่ง path ต่อบรรทัด, `#` เป็นหมายเหตุ) และเปลี่ยนผ่าน PR เท่านั้น. ระบุ **path ละเอียดพอที่จะไม่ครอบโฟลเดอร์ของทีม** — ใส่ `audit_modules/__init__.py` และ `audit_modules/sample/` ไม่ใส่ `audit_modules/` ทั้งโฟลเดอร์. path ใน allowlist และชื่อไฟล์ใต้ path นั้นต้องไม่มีช่องว่าง (คำสั่ง `xargs` แยกด้วยช่องว่าง) — ตรวจด้วย `git ls-files | grep -n '[[:space:]]'` ต้องว่าง. การตัด path ออกจาก allowlist ทำได้ผ่าน PR ตามปกติ: sync รอบถัดไปจะลบไฟล์นั้นจาก repo อบรม (§3.1)

| กลุ่ม | เนื้อหา |
|---|---|
| รวม (ตามไฟล์ allowlist) | โค้ดแอปและส่วนกลาง (`app.py`, `config.py`, `requirements.txt`, `.gitignore`, `.github/`, `core/`, `templates/`, `static/`, importer/validator/verifier ใน `importers/foxpro/`), `module_template/`, `audit_modules/__init__.py`, `audit_modules/sample/`, สคริปต์ Windows สามไฟล์, เครื่องมือติดตั้งแพ็กเกจ `scripts/dataset_package.py`, ตัวสร้าง Dataset สังเคราะห์ `scripts/create_synthetic_dataset.py`, tests ของโค้ดที่รวม, เอกสารทั่วไปใน `docs/` ที่แจกได้ตามเดิม (architecture, module-development, data-explorer, result-export, ui-guidelines, import-validation, คู่มือนี้) เอกสารฉบับอบรม `training/docs/`, สกิล Antigravity 5 ไฟล์ `.agents/skills/<ชื่อ>/SKILL.md` (รายไฟล์ ไม่ใส่ทั้ง `.agents/`) และ `docs/antigravity-workshop.md` |
| ฉบับอบรมแทนฉบับภายใน | `training/docs/getting-started.md`, `dataset-package.md`, `testing.md`, `ai-governance.md`, `shared-modules.md`, `acceptance.md` — ฉบับใน `docs/` ของ repo หลักมีรายละเอียดภายในจึงไม่คัด. allowlist คัดไฟล์ไป **path เดิม** เปลี่ยนชื่อระหว่างทางไม่ได้ จึงเก็บฉบับอบรมไว้ใต้ `training/docs/` ทั้งสอง repo และเอกสารที่แจกลิงก์ถึงฉบับอบรม |
| เฉพาะ repo อบรม (ไม่อยู่ใน allowlist) | `README.md`, `AGENTS.md`, `CHANGELOG.md`, `snapshot-manifest.json`, `docs/data-dictionary/proposals/README.md` — ตั้งต้นจาก `training/root-files/` ครั้งเดียวตอนสร้างชุดแรก (§2.4) แล้วแก้ผ่าน PR ใน repo อบรม; sync ไม่ลบหรือเขียนทับเพราะไม่อยู่ในรายการไฟล์ของ snapshot |
| ไม่รวม | `README.md`, `AGENTS.md`, `CHANGELOG.md` ของ repo หลัก; สคริปต์เตรียมข้อมูล/ดิกอื่นใน `scripts/` และ tests ของมัน; ตัวนำเข้าแบบแปลงค่าและไฟล์กฎแปลงค่าใน `importers/foxpro/` (กฎแปลงข้อมูลจริงรายตาราง/ฟิลด์ ไม่จำเป็นต่อการอบรม — allowlist ระบุเฉพาะ importer, validator และ verifier); เอกสารภายใน (สถานะโครงการ, decisions, delivery plan, GitHub workflow, Windows runbook, เอกสารทีม, เอกสารดิกและ privacy/import ของข้อมูลจริง, ฉบับภายในของห้าเอกสารข้างต้น); `training/snapshot-allowlist.txt` และ `training/root-files/` |
| รวม (ดิกฉบับอบรม) | `docs/data-dictionary/mem-loan-1.9.md` และ `.json` สร้างด้วย `--edition training`: คงสถานะ `inferred`/`unknown`, ไม่มีชุดคำถาม ค่าแถว จำนวนแถว หรือวิธีแปลงรายฟิลด์. ผ่านการตรวจ privacy โดย Integration Lead 13 ธ.ค. 2569 (การรับรองผูกกับ SHA-256 ของฉบับผู้สมัคร และไม่ใช่การยืนยันความหมาย). อยู่ใน allowlist รายไฟล์ (ห้ามใส่ทั้ง `docs/data-dictionary/` เพราะมีเอกสารเฉพาะ repo หลักและโฟลเดอร์ proposals ของทีม). ถ้าสร้างใหม่แล้วเนื้อหาเปลี่ยนนอกจากสถานะเผยแพร่/ชื่อผู้ตรวจ/วันที่ ต้องส่งตรวจ privacy ใหม่ก่อนคัด |
| ต้องตัดสิน | `docs/privacy-preparation.md`, `CATS_Next_Development_Brief.md` — ระหว่างนี้ไม่รวม |

เงื่อนไขก่อน merge allowlist: สร้าง staging จาก allowlist (§2.4) แล้วตัวตรวจลิงก์จบด้วย `exit=0`, tests ผ่านทั้งสองโหมด, ผู้ตรวจอ่านเอกสารที่คัดทั้งหมดว่าไม่มีคำสั่งให้ทีมใช้เครื่องมือที่ไม่ได้แจกและไม่มีรายละเอียดชุดข้อมูลวงจำกัด, และ grep ใน staging ไม่พบชื่อชุดข้อมูลภายในที่ Integration Lead กำหนดเป็นรายการคำต้องห้าม (เก็บรายการนอก Git)

### 2.4 คัด snapshot และทดสอบ — [หลัก] → [staging]

```sh
cd ~/work/cats-next
mkdir -p ~/work/tmp
grep -vE '^[[:space:]]*(#|$)' training/snapshot-allowlist.txt > ~/work/tmp/allow.txt
# สร้าง tar ก่อน; ถ้า path ใดไม่มีที่ <MAIN_SHA> คำสั่งจะล้มและไม่มีไฟล์ tar
xargs git archive --format=tar -o ~/work/tmp/snapshot.tar <MAIN_SHA> < ~/work/tmp/allow.txt
mkdir ~/work/snapshot-staging          # ต้องเป็นโฟลเดอร์ใหม่ที่ยังไม่มี
tar -x -f ~/work/tmp/snapshot.tar -C ~/work/snapshot-staging
```

`git archive` นำเฉพาะไฟล์ที่ Git track ที่ `<MAIN_SHA>` จึงไม่หยิบ `local_data/`, `.venv/` หรือไฟล์ที่ยังไม่ commit. จากนั้นเพิ่มไฟล์เฉพาะ repo อบรมจาก `training/root-files/` (README, AGENTS, CHANGELOG, ทะเบียน manifest ที่ยังไม่มีรายการ — รายการแรกเพิ่มหลังติด tag ตาม §2.6 — และ README ของโฟลเดอร์ proposals) แล้วทดสอบ:

```sh
cd ~/work/cats-next
git archive --format=tar <MAIN_SHA> training/root-files | tar -x -f - --strip-components=2 -C ~/work/snapshot-staging
```

แม่แบบ manifest มี `training_repository` เป็นตัวแทน `<TRAINING_REPOSITORY>`. **ก่อน commit snapshot แรก** ใส่ชื่อ repo อบรมที่ยืนยันแล้วตาม D01 (รูปแบบ `owner/name` สะกดและตัวพิมพ์ตามที่จะสร้างบน GitHub); §2.5 ตรวจชื่อนี้กับ repo ที่สร้างจริงอีกครั้งก่อน commit:

```sh
cd ~/work/snapshot-staging
python3 - '<OWNER/NAME ที่ยืนยันแล้ว>' <<'EOF'
import json, re, sys
repo, path = sys.argv[1], "snapshot-manifest.json"
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+", repo):
    raise SystemExit("ชื่อ repo ต้องเป็น owner/name ที่ยืนยันแล้ว")
m = json.load(open(path, encoding="utf-8"))
if m.get("training_repository") != "<TRAINING_REPOSITORY>" or m.get("releases"):
    raise SystemExit("snapshot-manifest.json ไม่ใช่แม่แบบตั้งต้น")
m["training_repository"] = repo
with open(path, "w", encoding="utf-8") as f:
    f.write(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
print("training_repository =", repo)
EOF
```

```sh
cd ~/work/snapshot-staging
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

ยังไม่สร้าง Dataset ในขั้นนี้: smoke ก่อนมี Dataset ต้องทำก่อน (ด้านล่าง)

```sh
cd ~/work/snapshot-staging
# ไฟล์ข้อมูลนอก local_data/ และ .venv/ (สองโฟลเดอร์นี้ .gitignore กันไว้) ต้องว่าง
find . \( -path ./local_data -o -path ./.venv \) -prune -o -type f \( -iname '*.dbf' -o -iname '*.fpt' -o -iname '*.sqlite*' -o -iname '*.db' -o -iname '*.csv' -o -iname '*.xls*' -o -iname '*.log' \) -print
# token/พาธเครื่อง: บรรทัดที่พบในคู่มือนี้เองเป็นบรรทัดคำสั่งตรวจ — ที่ไฟล์อื่นต้องว่าง
grep -rnIE --exclude-dir=.venv --exclude-dir=local_data 'TOK_[0-9a-f]{24}|PWD_[0-9a-f]{6}|ชื่อสมมติ_[0-9a-f]|/Users/[^/ ]+/' . || echo "ไม่พบ"
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
# ลิงก์ในเอกสาร .md ทุกไฟล์ต้องชี้ไฟล์ที่มีอยู่ใน staging: พบลิงก์เสีย → exit 1 และห้ามทำ §2.5
python3 - <<'EOF'
import re, pathlib
bad = 0
for f in pathlib.Path(".").rglob("*.md"):
    if ".venv" in f.parts or "local_data" in f.parts:
        continue
    for t in re.findall(r"\]\(([^)#\s]+)", f.read_text(encoding="utf-8")):
        if not re.match(r"[a-z]+:", t) and not (f.parent / t).exists():
            print(f, "->", t); bad += 1
print("ลิงก์เสีย", bad)
raise SystemExit(1 if bad else 0)
EOF
echo "exit=$?"                 # ต้องเป็น exit=0
```

smoke ก่อนมี Dataset (ตรงกับ Acceptance ข้อ 5): ตรวจก่อนว่ายังไม่มี Dataset ใน `local_data/` แล้วเปิดหน้าหลักผ่าน Flask test client:

```sh
cd ~/work/snapshot-staging
.venv/bin/python - <<'EOF'
import config
from app import create_app
if any(config.DATASETS_ROOT.glob("*/metadata.json")):
    raise SystemExit("มี Dataset อยู่แล้ว: smoke ข้อนี้ต้องทำก่อนสร้าง Dataset")
c = create_app({"TESTING": True, "SECRET_KEY": "smoke"}).test_client()
expect = {"/": "", "/modules": "sample-completeness", "/datasets": "ยังไม่มี Dataset ที่พร้อมใช้", "/explore": "ก่อนสำรวจข้อมูล"}
bad = 0
for url, text in expect.items():
    r = c.get(url)
    ok = r.status_code == 200 and text in r.get_data(as_text=True)
    print(("ผ่าน    " if ok else "ไม่ผ่าน ") + url); bad += not ok
raise SystemExit(1 if bad else 0)
EOF
echo "exit=$?"                 # ต้องเป็น exit=0
```

จากนั้น smoke อัตโนมัติกับ Dataset สังเคราะห์ (ตรวจว่า snapshot เปิด Explorer, โมดูลตัวอย่าง และ export ได้; **ไม่แทน** Acceptance ข้อ 6–14 ซึ่งทีม Windows ทำกับแพ็กเกจ Dataset อบรมใน §2.7):

```sh
cd ~/work/snapshot-staging
.venv/bin/python -m scripts.create_synthetic_dataset     # ต้องได้ "ผลตรวจทางเทคนิค: passed"; ผลอยู่ใน local_data/ ซึ่ง .gitignore กันไว้
.venv/bin/python - <<'EOF'
from app import create_app
c = create_app({"TESTING": True, "SECRET_KEY": "smoke"}).test_client()
c.post("/datasets/select", data={"dataset_id": "synthetic_demo"})
url = "/audit/sample/completeness/"
group = {"table": "SYN_MEMBER", "field": "SYN_GROUP"}
checks = [
    ("สำรวจ SYN_LOAN", c.get("/explore", query_string={"table": "SYN_LOAN"}), "SYN_LOAN"),
    ("โมดูลตัวอย่าง SYN_GROUP มีรายการ", c.get(url, query_string=group), "completed_with_exception"),
    ("โมดูลตัวอย่าง SYN_MEMID ไม่มีรายการ", c.get(url, query_string={"table": "SYN_MEMBER", "field": "SYN_MEMID"}), "completed_no_exception"),
    ("CSV", c.get(url + "export", query_string={**group, "format": "csv"}), ""),
    ("XLSX", c.get(url + "export", query_string={**group, "format": "xlsx"}), ""),
]
bad = 0
for name, r, text in checks:
    ok = r.status_code == 200 and (not text or text in r.get_data(as_text=True))
    print(("ผ่าน    " if ok else "ไม่ผ่าน ") + name); bad += not ok
raise SystemExit(1 if bad else 0)
EOF
echo "exit=$?"                 # ต้องเป็น exit=0
```

`.venv/` อยู่ใน `.gitignore` ที่คัดมาแล้ว จึงไม่เข้า commit ในขั้นถัดไป

### 2.5 สร้าง private repo ใหม่ที่ประวัติเริ่มจากชุดคัดกรอง — [staging]

ต้องยืนยันบัญชี/Organization เจ้าของ repo และรายชื่อผู้เข้าร่วมก่อน (D01). **ไม่ใช้ GitHub Fork** (fork พาประวัติของ repo หลักไปด้วยและผูกสิทธิ์กับต้นทาง) และ **ไม่ใช้ `git push --mirror`** (เขียนทับ ref ทั้งหมดรวม branch ทีม)

**ขั้น 1 — สร้าง repo ว่าง ตรวจชื่อ แล้ว stage และหยุดให้ตรวจรายการไฟล์ (ยังไม่ commit).** ชื่อที่ GitHub ตอบกลับต้องตรงกับ `training_repository` ใน manifest ทุกตัวอักษรและ repo ต้องยังว่าง; ถ้าไม่ตรง คำสั่งที่ต่อด้วย `&&` จะไม่ทำงาน ให้แก้ชื่อใน manifest (หรือจัดการ repo ที่สร้างผิด) ก่อนทำซ้ำ:

```sh
cd ~/work/snapshot-staging
TRAINING_REPO=$(python3 -c 'import json; print(json.load(open("snapshot-manifest.json", encoding="utf-8"))["training_repository"])')
gh repo create "$TRAINING_REPO" --private
ACTUAL=$(gh repo view "$TRAINING_REPO" --json nameWithOwner --jq .nameWithOwner)
EMPTY=$(gh repo view "$TRAINING_REPO" --json isEmpty --jq .isEmpty)
echo "manifest: $TRAINING_REPO / GitHub: $ACTUAL / ว่าง: $EMPTY"
test -n "$ACTUAL" && test "$ACTUAL" = "$TRAINING_REPO" && test "$EMPTY" = true \
  && git init -b main && git add -A && git status --short \
  && echo "หยุด: Integration Lead อ่านรายการไฟล์ข้างบนก่อนทำขั้น 2"
```

Integration Lead อ่านรายการที่ `git status --short` แสดงให้ครบ: ต้องมีเฉพาะ path ใน allowlist กับไฟล์จาก `training/root-files/`; ไม่มี `local_data/`, `.venv/` หรือไฟล์ข้อมูล (DBF/FPT/SQLite/CSV/Excel/log). ถ้าพบไฟล์ที่ไม่ควรมี ห้ามทำขั้น 2: ลบโฟลเดอร์ staging แล้วเริ่ม §2.4 ใหม่ (repo บน GitHub ยังว่าง ใช้ต่อได้).

**ขั้น 2 — commit และ push เมื่อ Integration Lead ยืนยันรายการแล้วเท่านั้น:**

```sh
cd ~/work/snapshot-staging
TRAINING_REPO=$(python3 -c 'import json; print(json.load(open("snapshot-manifest.json", encoding="utf-8"))["training_repository"])')
test "$(gh repo view "$TRAINING_REPO" --json isEmpty --jq .isEmpty)" = true \
  && git commit -m "Training snapshot from cats-next <MAIN_SHA>" \
  && git remote add origin "https://github.com/$TRAINING_REPO.git" && git push -u origin main
```

จากนั้นติด tag rc แรก:

```sh
cd ~/work/snapshot-staging
git tag -a training-v1.0.0-rc.1 -m "Training snapshot training-v1.0.0-rc.1" -m "main-repository: Thichaz/cats-next
main-commit: <MAIN_SHA>
allowlist-sha256: <ALLOWLIST_SHA256>"
git push origin training-v1.0.0-rc.1
```

`<ALLOWLIST_SHA256>` คำนวณใน [หลัก]: `git show <MAIN_SHA>:training/snapshot-allowlist.txt | shasum -a 256`. ใช้รูปแบบ annotation นี้กับทุก tag (สามบรรทัดนี้ขึ้นต้นบรรทัดตรงตามตัวอักษร เพราะ §3.1 และการตรวจ manifest อ่านจากบรรทัดเหล่านี้)

หลังจากนี้ใช้ clone ปกติเป็น [อบรม-IL]: `git clone https://github.com/<ชื่อใน manifest>.git ~/work/cats-next-training` แล้วลบ `~/work/snapshot-staging`. ในคู่มือส่วนถัดไป `example-org/cats-next-training` หมายถึงชื่อใน manifest

### 2.6 บันทึก commit ต้นทาง: annotation ของ tag และทะเบียน manifest — [อบรม-IL]

commit ไม่สามารถบรรจุ SHA ของตัวเองได้ จึงแยกบันทึกเป็นสองส่วน:

1. **annotation ของ tag** (สร้างพร้อม tag ใน §2.5, §3.5) บันทึก `main-commit` และ `allowlist-sha256` และไม่เปลี่ยนอีก — เป็นแหล่งอ้างอิงหลักของ tag นั้น
2. **ทะเบียน `snapshot-manifest.json` บน `main`** เพิ่มรายการ **หลัง** ติดและ push tag แล้ว ผ่าน branch `manifest/<tag>` และ PR. commit ที่ติด tag จึงมีทะเบียนถึงรายการก่อนหน้าเท่านั้น — ตรวจทะเบียนจาก `main` เสมอ ไม่ใช่จาก tag

```sh
cd ~/work/cats-next-training
git switch main && git pull --ff-only
git rev-parse 'training-v1.0.0-rc.1^{commit}'          # ค่า training_commit
git switch -c manifest/training-v1.0.0-rc.1
# แก้ snapshot-manifest.json: เพิ่มรายการตาม §9 (training_commit, main_commit, allowlist_sha256 จาก annotation)
python3 -m json.tool snapshot-manifest.json > /dev/null && echo "JSON ถูกต้อง"
git commit -am "Manifest: training-v1.0.0-rc.1"
git push -u origin manifest/training-v1.0.0-rc.1
gh pr create --base main --head manifest/training-v1.0.0-rc.1 --title "Manifest: training-v1.0.0-rc.1" --body "เพิ่มทะเบียนหลังติด tag"
```

หลัง merge ตรวจทะเบียนบน `main` เทียบกับ tag ทุกรายการ (ใช้ก่อนแจกและหลังทุก tag):

```sh
cd ~/work/cats-next-training
git fetch origin --tags
git show origin/main:snapshot-manifest.json > ~/work/tmp/manifest.json
python3 - ~/work/tmp/manifest.json <<'EOF'
import json, re, subprocess, sys
def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
origin = re.sub(r"(\.git)?/?$", "", git("remote", "get-url", "origin"))
repo_ok = origin.endswith("/" + manifest["training_repository"]) or origin.endswith(":" + manifest["training_repository"])
print(("ตรง     " if repo_ok else "ไม่ตรง  ") + "training_repository " + manifest["training_repository"])
bad = 0 if repo_ok else 1
for r in manifest["releases"]:
    tag = r["training_tag"]
    note = git("for-each-ref", "--format=%(contents)", "refs/tags/" + tag)
    ok = (git("rev-parse", "--verify", "-q", tag + "^{commit}") == r["training_commit"]
          and "main-commit: " + r["main_commit"] in note
          and "allowlist-sha256: " + r.get("allowlist_sha256", "") in note)
    print(("ตรง     " if ok else "ไม่ตรง  ") + tag); bad += not ok
sys.exit(1 if bad else 0)
EOF
```

ใน PR ทะเบียนเดียวกัน เพิ่มรายการรุ่นใน `CHANGELOG.md` ของ repo อบรม (ไฟล์เฉพาะ repo อบรม ไม่ใช่ของ repo หลัก). repo หลักบันทึกใน `CHANGELOG.md` ของตนผ่าน PR ว่า tag ใดคัดจาก commit ใด

### 2.7 ทีม Windows ทดสอบโค้ดคู่กับแพ็กเกจที่จะแจก — [ทีม]

หน่วยที่ทดสอบและแจกคือ **tag rc + แพ็กเกจ Dataset อบรมคู่เดียวกัน**. ก่อนให้ทีม Windows เริ่ม Integration Lead ประกาศใน issue ของ repo อบรม:
- `<RC_TAG>`
- Dataset ID
- SHA-256 ของแพ็กเกจ

Integration Lead สร้าง GitHub Release ของ `<RC_TAG>` เป็น **pre-release** และผู้ถือข้อมูลแนบ `<DATASET_ID>.zip` เป็น asset ของ Release นั้น (ZIP ไม่อยู่ใน Git commit และไม่แนบใน issue). ผู้ถือข้อมูลอัปโหลดเฉพาะหลังอนุมัติช่องทาง GitHub Release แล้ว. แพ็กเกจต้องเป็นฉบับที่ผู้ถือข้อมูลอนุมัติแล้วเท่านั้น (ขั้นตอนสร้างและอนุมัติอยู่ใน repo หลัก ไม่อยู่ในชุดอบรม). ถ้ายังไม่มีแพ็กเกจที่อนุมัติ ห้ามประกาศ rc นั้นว่าพร้อมแจก

ทีม Windows clone **repo อบรมจริง** ที่ tag rc (เช่น `training-v1.0.0-rc.1`; ไม่ใช้สำเนาจาก Mac) ในโฟลเดอร์ใหม่ที่ยังไม่มี Dataset. ทำตามลำดับใน [Acceptance ฉบับอบรม](../training/docs/acceptance.md):

ขั้น 1 — ติดตั้ง: clone, setup, tests (Acceptance ข้อ 1–4):

```bat
cd /d C:\work
git clone https://github.com/Thichaz/cats-next-training.git
cd cats-next-training
git switch -c team-win/<RC_TAG>-check <RC_TAG>
git rev-parse HEAD
scripts\setup.bat
scripts\check-environment.bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

ขั้น 2 — smoke ก่อนมี Dataset (Acceptance ข้อ 5): `dir` ต้องตอบว่าไม่พบไฟล์ (ยังไม่มี Dataset). จากนั้นเปิดแอป ตรวจ 4 ข้อใน [คู่มือทดสอบ](../training/docs/testing.md) ข้อ 2 แล้วหยุดด้วย Ctrl+C:

```bat
dir /b local_data\datasets
scripts\start.bat
```

ขั้น 3 — ดาวน์โหลด → ตรวจ checksum → วางแพ็กเกจ → technical verifier → ความสัมพันธ์ (Acceptance ข้อ 6–8 และ 11). ดาวน์โหลด `<DATASET_ID>.zip` ใต้ **Assets** ของ `https://github.com/Thichaz/cats-next-training/releases/tag/<RC_TAG>` (ไม่ใช่ Source code) และเก็บไว้นอกโฟลเดอร์ repo:

```bat
if not exist C:\cats-data mkdir C:\cats-data
certutil -hashfile C:\cats-data\<DATASET_ID>.zip SHA256
scripts\start.bat
```

รับแพ็กเกจที่ `http://127.0.0.1:8080/datasets` การ์ด **งานที่ 1 · รับชุดข้อมูลอบรมที่แจก** (เลือก ZIP + วาง SHA-256) ไม่ต้องปลดล็อก; รหัสจากคอนโซลใช้เฉพาะงานที่ 2 ข้อมูลหน่วยงานจริง. วิธีสำรองเมื่อหน้าเว็บรับไฟล์ไม่ได้: `.venv\Scripts\python.exe -m scripts.dataset_package install --package C:\cats-data\<DATASET_ID>.zip --sha256 <SHA-256 ที่ประกาศ>`. จากนั้นใน Command Prompt อีกหน้าต่าง:

```bat
.venv\Scripts\python.exe -m importers.foxpro.verify --dataset-id <DATASET_ID>
.venv\Scripts\python.exe -m scripts.dataset_package check-relationships --dataset-id <DATASET_ID>
```

ขั้น 4 — ตรวจในเว็บ: หน้า Dataset/Explorer, ภาษาไทย, ความเร็ว, CSV/XLSX ใน Excel, คัดลอกแม่แบบโมดูล, พอร์ต และ `git status` (Acceptance ข้อ 9–17)

รายงานผลใน issue ของ repo อบรม:
- SHA ของโค้ดที่ทดสอบ
- Dataset ID และ SHA-256 ของแพ็กเกจ
- Windows/Python/Excel version
- จำนวน tests ผ่าน/ล้ม
- เวลาที่จดในข้อ 13

ห้ามแนบค่าข้อมูล ภาพหน้าจอที่เห็นค่า หรือไฟล์ export. ผลที่ทำด้วยกรณีสำรอง (Dataset สังเคราะห์) ไม่นับเป็นการผ่าน rc สำหรับแจก

ถ้าพบปัญหาในโค้ด ให้แก้ใน repo หลักก่อน (§3) แล้วออก rc ถัดไป (`training-v1.0.0-rc.2`, `rc.3`, …) และให้ทีม Windows ทดสอบซ้ำ. ถ้าพบปัญหาในแพ็กเกจ ผู้ถือข้อมูลต้องสร้างแพ็กเกจใหม่ที่มี Dataset ID ใหม่และ SHA-256 ใหม่ แล้วออก rc ถัดไปเพื่อทดสอบคู่ใหม่ แม้โค้ดจะไม่เปลี่ยน. ชุดแจก `training-v1.0.0` ติดจาก **rc ล่าสุดที่ทีม Windows รายงานว่าผ่าน** (ผ่านตั้งแต่ `rc.1` ก็ใช้ `rc.1`) โดยชี้ **commit เดียวกัน** แม้ `main` จะมี commit ของทะเบียนต่อท้ายแล้วก็ตาม. คำสั่งด้านล่างตรวจว่า rc ที่ใส่เป็น rc ล่าสุดจริง และคัดลอกสามบรรทัดต้นทางจาก annotation ของ rc นั้น (ไม่พิมพ์ SHA เอง):

```sh
cd ~/work/cats-next-training
git fetch origin --tags
PASSED_RC='training-v1.0.0-rc.<N>'      # rc ที่ผ่านคู่กับแพ็กเกจที่จะแจก ตามรายงานของทีม Windows
LATEST_RC=$(git tag -l 'training-v1.0.0-rc.*' --sort=-v:refname | head -n 1)
echo "ผ่าน: $PASSED_RC / ล่าสุด: $LATEST_RC"
git for-each-ref --format='%(contents)' "refs/tags/$PASSED_RC" | grep -E '^(main-repository|main-commit|allowlist-sha256): ' > ~/work/tmp/rc-origin.txt
test "$PASSED_RC" = "$LATEST_RC" && test "$(wc -l < ~/work/tmp/rc-origin.txt | tr -d ' ')" = 3 \
  && git tag -a training-v1.0.0 "$PASSED_RC^{commit}" -m "Training snapshot training-v1.0.0" -m "$(cat ~/work/tmp/rc-origin.txt)" \
  && git push origin training-v1.0.0
```

ถ้า rc ที่ผ่านไม่ใช่ rc ล่าสุด (เช่น ออก `rc.2` แล้วแต่ยังไม่ได้ทดสอบ) คำสั่งจะไม่ติด tag: ให้ทดสอบ rc ล่าสุดก่อน. จากนั้นเพิ่มทะเบียนตาม §2.6 (รายการ `training-v1.0.0` ใช้ `previous_tag` = rc ที่ผ่าน และ `dataset_package` เดียวกับ rc นั้น; rc ก่อนหน้าทำเครื่องหมายเป็น `superseded`). แพ็กเกจที่แจกต้องเป็นไฟล์เดียวกับที่ทีม Windows ทดสอบ (SHA-256 ตรงกัน)

หลัง push tag ให้สร้าง Release ของ `training-v1.0.0` (ไม่ใช่ pre-release) และแนบ **ZIP ไฟล์เดิม** จาก Release ของ rc ที่ผ่าน แล้วตรวจ SHA-256 ของ asset ที่ดาวน์โหลดกลับ. ตัวอย่างคำสั่งของผู้ถือข้อมูล (ต้องมีสิทธิ์เขียน repo อบรม; ทำผ่านหน้าเว็บก็ได้). `<DATASET_ID>` และ SHA-256 ที่ประกาศมาจาก issue:

```sh
mkdir -p ~/work/tmp/final-asset && cd ~/work/tmp/final-asset
gh release download "$PASSED_RC" --repo Thichaz/cats-next-training --pattern '<DATASET_ID>.zip'
shasum -a 256 '<DATASET_ID>.zip'          # ต้องตรง SHA-256 ที่ประกาศคู่กับ rc
gh release create training-v1.0.0 --repo Thichaz/cats-next-training --verify-tag \
  --title training-v1.0.0 --notes 'Dataset ID และ SHA-256 ดู issue ประกาศรุ่น' '<DATASET_ID>.zip'
```

โฟลเดอร์ `~/work/tmp/final-asset` อยู่นอก repo. ลบ ZIP ในโฟลเดอร์นี้หลังตรวจ asset ของ final แล้ว. ถ้า ZIP เปลี่ยนต้องออก rc ใหม่และทดสอบคู่ใหม่ ห้ามแนบ ZIP อื่นใน final Release

## 3. อัปเดตจาก repo หลักไป repo อบรม

ทำเมื่อ PR ใน repo หลักที่จะส่งต่อ merge แล้ว. repo ทั้งสองมีประวัติแยกกัน จึงไม่ merge/cherry-pick ข้ามเรโป แต่นำ **เฉพาะไฟล์ใน allowlist** จาก commit ที่ตรวจแล้วมาเป็น commit ใหม่ใน branch อัปเดต แล้วส่ง PR

### 3.1 เตรียมใน repo หลัก — [อบรม-IL] → [หลัก]

sync ต้องลบไฟล์ที่ snapshot ก่อนหน้าเคยวางไว้แต่ไม่อยู่ใน snapshot ใหม่แล้ว — ทั้งไฟล์ที่ถูกลบใน repo หลัก และไฟล์ที่ path ถูกตัดออกจาก allowlist. รายการไฟล์ของ snapshot ก่อนหน้าคำนวณจาก repo หลักที่ `main-commit` ใน annotation ของ tag ล่าสุด กับ allowlist ณ commit นั้น (ไม่ใช้ allowlist ปัจจุบัน)

```sh
cd ~/work/cats-next-training
git fetch origin --tags
git for-each-ref --format='%(contents)' refs/tags/<TAG_ล่าสุด> | sed -n 's/^main-commit: //p'   # <MAIN_SHA_ก่อนหน้า>

cd ~/work/cats-next
git switch main && git pull --ff-only
git rev-parse HEAD                                        # <MAIN_SHA> ใหม่
git show <MAIN_SHA_ก่อนหน้า>:training/snapshot-allowlist.txt | grep -vE '^[[:space:]]*(#|$)' > ~/work/tmp/prev-allow.txt
git show <MAIN_SHA>:training/snapshot-allowlist.txt | grep -vE '^[[:space:]]*(#|$)' > ~/work/tmp/allow.txt
xargs git ls-tree -r --name-only <MAIN_SHA_ก่อนหน้า> -- < ~/work/tmp/prev-allow.txt | sort > ~/work/tmp/prev-files.txt
xargs git ls-tree -r --name-only <MAIN_SHA> -- < ~/work/tmp/allow.txt | sort > ~/work/tmp/new-files.txt
comm -23 ~/work/tmp/prev-files.txt ~/work/tmp/new-files.txt > ~/work/tmp/deleted.txt
cat ~/work/tmp/deleted.txt                                # ไฟล์ที่จะถูกลบจากชุดอบรม — อ่านทุกบรรทัด
cat ~/work/tmp/prev-allow.txt ~/work/tmp/allow.txt | sort -u > ~/work/tmp/check-paths.txt
xargs git diff --stat <MAIN_SHA_ก่อนหน้า> <MAIN_SHA> -- < ~/work/tmp/check-paths.txt   # สิ่งที่จะเปลี่ยนในชุดอบรม
rm -f ~/work/tmp/snapshot.tar
xargs git archive --format=tar -o ~/work/tmp/snapshot.tar <MAIN_SHA> < ~/work/tmp/allow.txt
```

ถ้า `git archive` ล้ม (path ใน allowlist ไม่มีที่ `<MAIN_SHA>`) **หยุด** แล้วแก้ allowlist ผ่าน PR ก่อน — ห้ามทำ 3.2 ต่อโดยไม่มีไฟล์ tar. `prev-files.txt` และ `deleted.txt` แนบสรุป (จำนวนและชื่อไฟล์) ในคำอธิบาย PR sync

### 3.2 สร้าง branch อัปเดตใน repo อบรม — [อบรม-IL]

**ตรวจก่อน sync** (บน `main` ของ repo อบรม):

```sh
cd ~/work/cats-next-training
git switch main && git pull --ff-only
# (1) การแก้ไฟล์กลางตั้งแต่ tag ล่าสุด — จะถูกเขียนทับหรือลบ
xargs git diff --name-status <TAG_ล่าสุด> main -- < ~/work/tmp/check-paths.txt
# (2) ไฟล์เกิน: ไฟล์ใต้ path ของ allowlist เดิมหรือใหม่ที่ไม่ได้มาจาก snapshot ก่อนหน้า ต้องว่าง
xargs git ls-files -- < ~/work/tmp/check-paths.txt | sort | comm -23 - ~/work/tmp/prev-files.txt > ~/work/tmp/extra-before.txt
cat ~/work/tmp/extra-before.txt
```

ข้อ (2) จับไฟล์ที่ทีมเพิ่มใต้ path ของ allowlist (เช่น ใต้ path ที่ repo หลักกำลังตัดออก ซึ่ง sync จะไม่ลบเพราะไม่อยู่ใน `prev-files.txt`) และ path ใหม่ใน allowlist ที่บังเอิญครอบไฟล์ของทีม. ถ้าไม่ว่าง **หยุด** — คำสั่ง sync ด้านล่างไม่ทำงานเมื่อไฟล์นี้ไม่ว่าง — แล้วตัดสินทีละไฟล์และบันทึกใน issue/PR: (ก) นำกลับ repo หลักตาม §4 (path นั้นต้องอยู่ใน allowlist ใหม่ด้วยถ้าจะคงเป็นไฟล์กลาง), (ข) ย้ายไปโฟลเดอร์ของทีมนอก allowlist ผ่าน PR ใน repo อบรม, หรือ (ค) เอาออกผ่าน PR ใน repo อบรมหลังแจ้งทีม; หรือแก้ allowlist ใหม่ไม่ให้ครอบโฟลเดอร์ทีม. เมื่อ merge แล้วเริ่ม §3.1 ใหม่

ถ้าข้อ (1) ไม่ว่าง ทุกไฟล์ต้องมีข้อสรุปและบันทึกในคำอธิบาย PR sync: (ก) นำกลับ repo หลักแล้วตาม §4 — ไฟล์จาก repo หลักมีการแก้นั้นแล้ว, หรือ (ข) ไม่นำกลับ — การแก้จะหายเมื่อ merge sync จึงต้องแจ้งทีมเจ้าของ PR ก่อน

**sync และตรวจผล:**

```sh
cd ~/work/cats-next-training
test ! -s ~/work/tmp/extra-before.txt && test -s ~/work/tmp/snapshot.tar \
  && git switch -c sync/main-<MAIN_SHA_7ตัว> \
  && git rm -q --ignore-unmatch --pathspec-from-file="$HOME/work/tmp/prev-files.txt" \
  && tar -x -f ~/work/tmp/snapshot.tar -C . \
  && git add -A --pathspec-from-file="$HOME/work/tmp/allow.txt"
if [ "$(git branch --show-current)" = "sync/main-<MAIN_SHA_7ตัว>" ]; then
  git diff --cached --name-status        # เทียบกับผล diff ใน 3.1
  # ตรวจผล: ทั้งสามรายการต้องว่าง
  git ls-files | sort > ~/work/tmp/index.txt
  echo "-- ควรถูกลบแต่ยังอยู่:"; comm -12 ~/work/tmp/deleted.txt ~/work/tmp/index.txt
  echo "-- ไฟล์ใหม่ที่ขาด:"; comm -23 ~/work/tmp/new-files.txt ~/work/tmp/index.txt
  echo "-- ไฟล์เกินใต้ path เดิมและใหม่:"; xargs git ls-files -- < ~/work/tmp/check-paths.txt | sort | comm -13 ~/work/tmp/new-files.txt -
else
  echo "หยุด: ยังไม่ได้สร้าง branch sync (มีไฟล์เกิน ไม่มีไฟล์ tar หรือคำสั่งล้ม)"
fi
```

ขั้นนี้ลบเฉพาะไฟล์ใน `prev-files.txt` จึงไม่แตะโมดูลทีม, proposals และไฟล์เฉพาะ repo อบรม (`README.md`, `AGENTS.md`, `CHANGELOG.md`, `snapshot-manifest.json`) ซึ่งอยู่นอกรายการ

### 3.3 ตรวจ privacy และ tests — [อบรม-IL]

```sh
git diff --cached | grep -nIE 'TOK_[0-9a-f]{24}|PWD_[0-9a-f]{6}|ชื่อสมมติ_[0-9a-f]|/Users/[^/ ]+/' || echo "ไม่พบ"
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
```

รันตัวตรวจลิงก์ของ §2.4 ใน clone นี้ด้วย (ต้อง `exit=0`) — การตัด path ออกจาก allowlist อาจทำให้ลิงก์ในเอกสารที่ยังแจกเสีย. (สร้าง `.venv` ใน clone นี้ครั้งแรกด้วย `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt`)

### 3.4 commit, เปิด PR และให้ทีม Windows ทดลอง — [อบรม-IL] / [ทีม]

```sh
git commit -m "Sync from cats-next <MAIN_SHA>"
git push -u origin sync/main-<MAIN_SHA_7ตัว>
gh pr create --base main --head sync/main-<MAIN_SHA_7ตัว> \
  --title "Sync from cats-next <MAIN_SHA_7ตัว>" \
  --body "ต้นทาง: cats-next <MAIN_SHA>; PR ต้นทาง: #<เลข>; tests macOS: <ผล>; รอผล Windows"
```

ทีม Windows ทดสอบ branch นั้นก่อน merge:

```bat
cd /d C:\work\cats-next-training
git fetch origin
git switch -c team-win/check-sync origin/sync/main-<MAIN_SHA_7ตัว>
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
scripts\start.bat
```

(รัน `pip install` เฉพาะเมื่อ `requirements.txt` เปลี่ยน; ถ้าไม่มี `.venv` ให้รัน `scripts\setup.bat`)

### 3.5 merge, ติด tag, บันทึก, แจ้งทีม — [อบรม-IL]

Integration Lead merge PR (แบบ merge commit) เมื่อ Windows ผ่าน แล้ว:

```sh
cd ~/work/cats-next-training
git switch main && git pull --ff-only
git rev-parse HEAD                                    # <TRAINING_SHA> = merge commit ของ PR sync
git tag -a training-v1.0.1 -m "Training snapshot training-v1.0.1" -m "main-repository: Thichaz/cats-next
main-commit: <MAIN_SHA>
allowlist-sha256: <ALLOWLIST_SHA256>"
git push origin training-v1.0.1
```

จากนั้นเพิ่มทะเบียนผ่าน PR `manifest/training-v1.0.1` และรันคำสั่งตรวจทะเบียนตาม §2.6 (ไม่ใส่รายการของ tag ไว้ใน PR sync เพราะ SHA ของ commit ที่ติด tag ยังไม่มีขณะนั้น). แจ้งทีมใน issue ประกาศ: tag ใหม่, สรุปสิ่งที่เปลี่ยน, ต้อง `pip install` ใหม่หรือไม่, วิธีรับอัปเดต (§6.3)

**ห้ามทับ branch ทีม:** Integration Lead ไม่ push, rebase หรือ reset branch ของทีม; ทีมรับ `main` ใหม่เองด้วย merge

### 3.6 ย้อนกลับเมื่ออัปเดตมีปัญหา — [อบรม-IL]

ไม่ลบ/ย้าย tag และไม่ force push. ย้อนด้วย revert ผ่าน PR:

```sh
cd ~/work/cats-next-training
git switch main && git pull --ff-only
git switch -c revert/sync-<MAIN_SHA_7ตัว>
git revert -m 1 <MERGE_SHA>              # merge commit ของ PR sync
.venv/bin/python -m pytest -q
git push -u origin revert/sync-<MAIN_SHA_7ตัว>
gh pr create --base main --head revert/sync-<MAIN_SHA_7ตัว> --title "Revert sync <MAIN_SHA_7ตัว>" --body "เหตุผล: <อาการ>; ผล tests: <ผล>"
```

revert คืนไฟล์ที่ sync ลบไป และลบไฟล์ที่ sync เพิ่ม (ซ้อมแล้ว: ไฟล์ใน allowlist กลับตรงกับ snapshot ก่อนหน้า). หลัง merge และ Windows ผ่าน ให้ติด tag ใหม่ (เช่น `training-v1.0.2`) ที่มีสถานะย้อนแล้ว โดย annotation ใช้ `main-commit` และ `allowlist-sha256` **ของ tag ก่อน sync ที่ถูกย้อน** (เนื้อหาไฟล์กลางกลับเป็นชุดนั้น — sync ครั้งถัดไปจึงคำนวณไฟล์ที่ต้องลบได้ถูก) แล้วเพิ่มทะเบียนโดยทำเครื่องหมาย tag ที่ถูกย้อนเป็น `withdrawn`. ระหว่างรอ ทีมที่ติดปัญหาเริ่ม branch ใหม่จาก tag ที่ดีล่าสุดได้: `git switch -c team-03/<งาน>-retry training-v1.0.0`. แก้ต้นเหตุใน repo หลักแล้ว sync ใหม่ตาม §3

## 4. รับผลงานจาก repo อบรมกลับ repo หลัก

1. ทีมส่ง PR เข้า `main` ของ repo อบรมก่อนเสมอ (§7.2). Review: ผู้ตรวจร่วม 1 คน + Integration Lead; กฎตรวจสอบต้องมีผู้สอบบัญชียืนยันหรือระบุ `รอยืนยัน`; ความหมายข้อมูลตาม §5
2. เฉพาะ PR ที่ merge แล้วใน repo อบรมจึงนำกลับ และนำ **เฉพาะการเปลี่ยนแปลงของ PR นั้น** — ไม่ใช้ diff จาก tag ฐานถึง `main` หรือสำเนาโฟลเดอร์ ณ `main` เพราะอาจรวมการแก้ไฟล์เดียวกันจาก PR อื่นที่ยังไม่ได้อนุมัติให้เข้า repo หลัก. PR ใน repo อบรมต้อง merge แบบ merge commit (§3.5); diff ระหว่าง parent แรกกับ merge commit คือสิ่งที่ PR นั้นนำเข้า `main` พอดี แม้ทีมจะ merge `main` เข้า branch ระหว่างทำงาน (ซ้อมแล้ว):

```sh
cd ~/work/cats-next-training
git fetch origin
gh pr view <เลข PR> --json state,mergeCommit,files --jq '.state, .mergeCommit.oid, .files[].path'   # ต้อง MERGED
git diff --name-status <MERGE_SHA>^1 <MERGE_SHA>       # รายชื่อไฟล์ต้องตรงกับ files ของ PR
git diff --binary <MERGE_SHA>^1 <MERGE_SHA> -- audit_modules/loan/interest_check core/data_access.py > ~/work/tmp/from-training.patch
git apply --stat ~/work/tmp/from-training.patch        # ไม่มี gh: หา merge commit ด้วย git log --merges --oneline --grep '#<เลข PR>' main
```

ระบุ path หลัง `--` เฉพาะที่อนุมัติให้เข้า repo หลัก (path ตัวอย่างข้างบน); path ที่มีเฉพาะใน repo อบรม (เช่น proposals ของทีมซึ่งนำกลับตาม §5) ใส่เมื่ออนุมัติเท่านั้น. **อ่านเนื้อหา patch ทั้งไฟล์** ก่อนนำเข้า: ต้องไม่มีค่าแถว token พาธเครื่อง หรือไฟล์ข้อมูล และทุก hunk ต้องตรงกับ diff ที่ review ในหน้า PR

```sh
grep -nIE 'TOK_[0-9a-f]{24}|PWD_[0-9a-f]{6}|ชื่อสมมติ_[0-9a-f]|/Users/[^/ ]+/|^\+\+\+ .*\.(dbf|fpt|sqlite3?|db|csv|xlsx?)$' ~/work/tmp/from-training.patch || echo "ไม่พบ"

cd ~/work/cats-next
git switch main && git pull --ff-only
git switch -c feat/from-training-pr-<เลข PR>
git apply --check ~/work/tmp/from-training.patch && git apply --index ~/work/tmp/from-training.patch
git status --short
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q -p no:cacheprovider --import-mode=importlib
git commit -m "From training PR #<เลข PR> (team-03): interest check module"
git push -u origin feat/from-training-pr-<เลข PR>
gh pr create --base main --head feat/from-training-pr-<เลข PR> \
  --title "Interest check module (team-03, training PR #<เลข PR>)" \
  --body "ที่มา: example-org/cats-next-training PR #<เลข PR>, merge commit <MERGE_SHA> (diff จาก parent แรก); ไฟล์: <รายชื่อ>; tests: <ผล>; ผู้ยืนยันกฎ: <ผู้สอบบัญชี หรือ รอยืนยัน>; ผู้ยืนยันความหมายข้อมูล: <ชื่อ หรือ inferred/unknown>"
```

3. ถ้า `git apply --check` ล้ม (repo หลักเปลี่ยนไปแล้วในไฟล์เดียวกัน) ให้แก้ด้วยมือตามเนื้อหา patch ทีละ hunk แล้วทดสอบ และระบุในคำอธิบาย PR ว่าปรับมือ. หลาย PR ที่อนุมัติ: ทำทีละ PR ตามลำดับที่ merge ใน repo อบรม (หนึ่ง patch ต่อ PR). ห้าม `git pull`/`git merge` จาก repo อบรม หรือเพิ่ม repo อบรมเป็น remote เพื่อรวมประวัติ — ประวัติของ repo อบรมไม่กลับเข้ามาอัตโนมัติ
4. PR ใน repo หลักต้องมีผลทดสอบ ผู้ยืนยันกฎ และอ้าง PR ต้นทาง; merge ตาม `docs/github-workflow.md` (เฉพาะ repo หลัก). เครดิตสมาชิกทีมใส่ในคำอธิบาย PR หรือ trailer `Co-authored-by:` เฉพาะเมื่อสมาชิกยินยอมให้ใช้อีเมล
5. เมื่อ sync รอบถัดไป ไฟล์กลางที่นำกลับแล้วจะมาจาก repo หลักตาม allowlist; โมดูลทีมที่อยู่นอก allowlist คงอยู่ใน repo อบรมตามเดิม

## 5. งานดิกของ 10 ทีม

- ฐานของงานคือ **ดิกฉบับอบรม** `docs/data-dictionary/mem-loan-1.9.md` (คนอ่าน) และ `.json` (AI อ่าน) ซึ่งบอกชื่อ ชนิด ความสัมพันธ์ และสถานะ `inferred`/`unknown` ของทุกตาราง/ฟิลด์ (ผ่านการตรวจ privacy แล้ว อยู่ในชุดแจกตาม §2.3). Dataset สังเคราะห์ (`SYN_*`) ไม่ใช่โครงสร้าง Mem + Loan จึงไม่ใช่หลักฐานความหมาย
- Integration Lead แบ่งตาราง/ฟิลด์ให้แต่ละทีมใน issue เพื่อไม่ให้ซ้ำ (ประกาศก่อนเริ่มงานดิก)
- ใช้ Antigravity ช่วยได้ด้วยสกิล `cats-dictionary-proposal`: agent อ่านได้เฉพาะดิกฉบับอบรม issue ที่มอบหมาย และไฟล์ข้อเสนอของทีม — ไม่เปิด `local_data/` และไม่รับค่าจาก Dataset วงจำกัด
- แต่ละทีมเสนอในไฟล์ของตนเท่านั้น: `docs/data-dictionary/proposals/team-NN.json` (โฟลเดอร์นี้มีเฉพาะใน repo อบรม). ไม่แก้ไฟล์ดิกกลางหรือไฟล์ของทีมอื่น จึงไม่ชนกัน
- รายละเอียดทั้งหมดที่ทีมต้องใช้อยู่ในหัวข้อนี้ (เอกสารดิกฉบับเต็มของ repo หลักไม่ได้คัดไปชุดอบรม เพราะอธิบายเครื่องมือที่ทำงานกับหลักฐานส่วนตัว). รูปแบบเดียวกับที่ตัวสร้างดิกใน repo หลักตรวจรับ:

```json
{
  "proposal_version": "1",
  "prepared_by": "team-03",
  "basis_note": "ข้อเสนอจากชื่อ ชนิดข้อมูล และผล join ในชุดอบรม; ไม่ใช่การยืนยัน",
  "tables": {
    "<ตารางที่ได้รับมอบหมาย>": {"meaning": "<ความหมายที่เสนอ>", "basis": "<หลักฐาน เช่น ฟิลด์คีย์อ้างอิงตารางใด ชื่อตาราง>"}
  },
  "fields": {
    "<ตาราง>.<ฟิลด์>": {"meaning": "<ความหมายที่เสนอ>", "basis": "<หลักฐาน เช่น ชื่อฟิลด์ ชนิดข้อมูล>", "note": "<ข้อสงสัย (ไม่บังคับ)>"}
  }
}
```

- ข้อกำหนดที่ตรวจเมื่อนำเข้า repo หลัก (ไม่ผ่านข้อใด ไฟล์ทั้งไฟล์ถูกปฏิเสธ):
  - คีย์ระดับบนมีได้เฉพาะ `proposal_version` (ต้องเป็น `"1"`), `prepared_by`, `basis_note`, `tables`, `fields`; แต่ละรายการมีได้เฉพาะ `meaning`, `basis`, `note`
  - ทุกรายการต้องมี `meaning` และ `basis` ที่ไม่ว่าง
  - ชื่อตาราง/ฟิลด์ต้องมีในดิกฉบับอบรม (สะกดตามดิก) — ห้ามคิดชื่อขึ้นเอง
  - **ห้ามมีตัวเลขใน `meaning`/`basis`/`note`** (จำนวน ร้อยละ ช่วงค่า ปี) ยกเว้นตัวเลขที่เป็นส่วนของชื่อ เช่น `USERGROUP2`; ตัวเลขหลักฐานดึงจากรายงานผลรวมเสมอ
  - ห้ามใส่ค่าแถว ตัวอย่างค่า token วันที่รายแถว ชื่อบุคคล/สหกรณ์ หรือพาธ
- สิ่งที่ยังไม่รู้ ไม่ต้องใส่ — ระบบคงเป็น `unknown` (`รอยืนยัน`) เอง; สิ่งที่ใส่จะเผยแพร่ได้สูงสุดเป็น `inferred` (อนุมานจากหลักฐาน). ทีมไม่ตั้งสถานะ `verified` เอง
- ตรวจก่อน PR บน Windows: `.venv\Scripts\python.exe -m json.tool docs\data-dictionary\proposals\team-03.json` (ตรวจได้เฉพาะรูปแบบ JSON; ข้อกำหนดชื่อและตัวเลข Integration Lead ตรวจตอนนำเข้า)
- ส่งงาน: commit เฉพาะไฟล์ของทีม (§7.2) เปิด PR เข้า `main` ของ repo อบรม ระบุในคำอธิบาย PR ว่าเสนอตาราง/ฟิลด์ใด หลักฐานประเภทใด และรายการที่ยังไม่แน่ใจ
- `verified` ต้องมาจากผู้รับผิดชอบข้อมูลผ่านไฟล์ตัดสินใน repo หลัก (`local_data/`, ไม่อยู่ใน Git); กฎตรวจสอบบัญชีต้องผ่านผู้สอบบัญชี
- นำกลับ repo หลักตาม §4 (เฉพาะ PR ที่ merge แล้ว). ตัวสร้างดิกรับไฟล์ข้อเสนอได้ทีละไฟล์ — การรวมไฟล์ของ 10 ทีมเป็นไฟล์เดียว (และตัดสินเมื่อสองทีมเสนอต่างกัน ให้คง `unknown` พร้อมเพิ่มคำถาม) ยังไม่มีเครื่องมือ; Integration Lead รวมด้วยมือแล้วรันตัวสร้างดิกใน repo หลัก ซึ่งตรวจข้อกำหนดข้างต้นและชื่อตาราง/ฟิลด์กับหลักฐาน

## 6. อัปเดตระหว่างอบรม

### 6.1 แยกประเภท

| ประเภท | ตัวอย่าง | วิธี | tag |
|---|---|---|---|
| **แก้ด่วน** (ทำงานต่อไม่ได้) | แอปเปิดไม่ได้, tests ล้มบน Windows, setup ล้ม, หน้า Explorer/Registry ใช้ไม่ได้, พบข้อมูลจำกัดสิทธิ์ | แก้ใน repo หลัก → sync ทันที (§3) โดยรวมเฉพาะการแก้นั้น | patch: `training-v1.0.1`, `v1.0.2` … ออกทันทีหลัง Windows ผ่าน |
| **ปรับปรุงทั่วไป** | ปรับ UI, เอกสาร, API เสริม | รวมเป็นชุดตามรอบที่ประกาศ (เช่น หลังจบวัน) | minor: `training-v1.1.0` |
| **งานทีม** | โมดูล, proposals ที่ merge ใน repo อบรม | ไม่ต้องติด tag; ทีมอื่นรับผ่าน `main` | — |

**พบข้อมูลจำกัดสิทธิ์ใน repo อบรม:** หยุด merge ทุก PR, แจ้ง Integration Lead และผู้กำกับโครงการทันที, ไม่ revert เองเพราะข้อมูลยังอยู่ในประวัติ; ประเมินการถอนสิทธิ์/หมุน credential/สร้าง repo ใหม่จาก snapshot ที่สะอาด

### 6.2 ทีม Windows ทดสอบซ้ำ

ทุก tag แก้ด่วนและ minor: ทีม Windows ทำ §3.4 กับ branch sync ก่อน merge และตรวจอีกครั้งที่ tag หลัง merge:

```bat
cd /d C:\work\cats-next-training
git fetch origin --tags
git switch -c team-win/check-v1.0.1 training-v1.0.1
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
scripts\start.bat
```

แพ็กเกจที่ติดตั้งแล้วใช้ต่อได้ถ้าประกาศว่าแพ็กเกจไม่เปลี่ยน. หลังสลับ tag ให้รัน `.venv\Scripts\python.exe -m importers.foxpro.verify --dataset-id <DATASET_ID>` และ `.venv\Scripts\python.exe -m scripts.dataset_package check-relationships --dataset-id <DATASET_ID>` ซ้ำ

**ขอบเขตการตรวจ:**
- แก้ด่วนที่ต้องรีบ: ตรวจอย่างน้อย tests ทั้งสองโหมด, สองคำสั่งข้างบน, หน้าที่เกี่ยวกับการแก้ และหน้าสถานะโมดูล
- ชุด minor หรือแพ็กเกจรุ่นใหม่: ตรวจครบตาม §2.7

### 6.3 ทีมที่มี branch เปิดอยู่รับ `main` ใหม่ — [ทีม]

ใช้ merge ไม่ใช้ rebase (ไม่ต้อง force push และไม่กระทบ PR ที่เปิดอยู่):

```bat
cd /d C:\work\cats-next-training
git status
git switch main
git pull --ff-only
git switch team-03/interest-check
git merge main
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
git push
```

- `git status` ต้องสะอาดก่อนสลับ branch; ถ้ามีงานค้างให้ commit ก่อน
- `pip install` เมื่อประกาศว่า `requirements.txt` เปลี่ยน
- ถ้า merge ขัดแย้งในไฟล์กลาง ให้เลือกเนื้อหาจาก `main` (`git checkout --theirs -- <ไฟล์>` แล้ว `git add <ไฟล์>`) และย้ายการแก้ของทีมไปไว้ในโฟลเดอร์ทีม; ถ้าขัดแย้งในไฟล์ของทีมเองให้แก้แล้ว `git add` จากนั้น `git commit`. ไม่แน่ใจให้หยุดด้วย `git merge --abort` และถาม Integration Lead

## 7. คำสั่งของทีม (Windows Command Prompt) — [ทีม]

### 7.1 Clone และสร้าง branch จาก tag (ครั้งแรก)

```bat
cd /d C:\work
git clone https://github.com/Thichaz/cats-next-training.git
cd cats-next-training
git switch -c team-03/interest-check training-v1.0.0
scripts\setup.bat
scripts\check-environment.bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

ถ้าทำ [Acceptance ฉบับอบรม](../training/docs/acceptance.md) ให้ทำข้อ 5 (smoke ก่อนมี Dataset: `dir /b local_data\datasets` ต้องไม่พบไฟล์ แล้ว `scripts\start.bat`) ตรงนี้ก่อนติดตั้งแพ็กเกจ. จากนั้นดาวน์โหลด `<DATASET_ID>.zip` ใต้ **Assets** ของ Release ของ tag (ไม่ใช่ Source code) ตรวจ SHA-256 และติดตั้งแพ็กเกจตาม [รับและตรวจแพ็กเกจ](../training/docs/dataset-package.md) ข้อ 2–5:

```bat
if not exist C:\cats-data mkdir C:\cats-data
certutil -hashfile C:\cats-data\<DATASET_ID>.zip SHA256
scripts\start.bat
```

รับแพ็กเกจที่ `http://127.0.0.1:8080/datasets` การ์ด **งานที่ 1 · รับชุดข้อมูลอบรมที่แจก** (เลือก ZIP + วาง SHA-256) ไม่ต้องปลดล็อก; รหัสจากคอนโซลใช้เฉพาะงานที่ 2 ข้อมูลหน่วยงานจริง. วิธีสำรองเมื่อหน้าเว็บรับไฟล์ไม่ได้: `.venv\Scripts\python.exe -m scripts.dataset_package install --package C:\cats-data\<DATASET_ID>.zip --sha256 <SHA-256 ที่ประกาศ>`. จากนั้นใน Command Prompt อีกหน้าต่าง:

```bat
.venv\Scripts\python.exe -m importers.foxpro.verify --dataset-id <DATASET_ID>
.venv\Scripts\python.exe -m scripts.dataset_package check-relationships --dataset-id <DATASET_ID>
```

**จุดเริ่มต้นเดียวกันทุกทีม:**
- ทั้ง 10 ทีมและทีม Windows เริ่มจาก tag เดียวกัน `training-v1.0.0` และแพ็กเกจเดียวกัน (SHA-256 เดียวกัน)
- ชื่อ branch ขึ้นต้นด้วยรหัสทีม
- ถ้ายังไม่ได้รับแพ็กเกจ ให้ใช้กรณีสำรองด้วย Dataset สังเคราะห์ ([รับและตรวจแพ็กเกจ](../training/docs/dataset-package.md) ข้อ 6)
- ขั้นตอนใช้งานแอปอยู่ใน [เริ่มต้นใช้งาน](../training/docs/getting-started.md)

### 7.2 Commit, push และเปิด PR

```bat
cd /d C:\work\cats-next-training
git status
git add audit_modules\loan\interest_check docs\data-dictionary\proposals\team-03.json
git diff --cached --name-only
git commit -m "team-03: add interest check module draft"
git push -u origin team-03/interest-check
gh pr create --base main --head team-03/interest-check --title "team-03: interest check" --body-file pr-body.md
```

- `git add` ระบุ path ของทีม ไม่ใช้ `git add .`; `git diff --cached --name-only` ต้องไม่มี DBF/FPT/SQLite/CSV/Excel/log/`local_data/`
- ไม่มี `gh` ให้เปิด PR ที่หน้า GitHub ของ repo อบรม (Compare & pull request) โดย base = `main`
- เนื้อหา PR ตาม `.github/pull_request_template.md`; เปิดเป็น draft ได้ตั้งแต่เริ่ม (`--draft`) แล้วเปลี่ยนเป็น ready เมื่อ tests ผ่าน
- `pr-body.md` เป็นไฟล์ชั่วคราวนอก Git (ลบหลังใช้ หรือใช้ `--body "..."` แทน)

## 8. ข้อมูลและการตรวจรับ

**Dataset ที่ใช้:**
- Dataset หลักของการอบรมคือ **แพ็กเกจ Dataset อบรม** ที่ผู้ถือข้อมูลอนุมัติ ไฟล์เดียวกันทุกทีม
- แนบเป็น asset ของ private GitHub Release ของ tag ใน repo อบรม (ไม่อยู่ใน Git commit) ตามขอบเขตที่ผู้ถือข้อมูลอนุมัติ
- ผ่านการปกปิดแต่ **ไม่ใช่ข้อมูลนิรนาม**
- SHA-256 ประกาศใน issue แยกจากตัวไฟล์
- ติดตั้งด้วย `scripts.dataset_package` ลง `local_data\datasets\` ซึ่งอยู่ใน `.gitignore` ([รับและตรวจแพ็กเกจ](../training/docs/dataset-package.md))
- การสร้างและอนุมัติแพ็กเกจเป็นงานของผู้ถือข้อมูลใน repo หลัก. เครื่องมือแปลงข้อมูลและกฎการแปลงไม่อยู่ใน repo อบรม

**ข้อมูลสังเคราะห์:**
- ใช้กับ automated tests, fixture, ภาพหน้าจอ/ค่าที่ส่งให้ AI และกรณีสำรอง (`scripts.create_synthetic_dataset`)
- ห้ามคัดค่าจากแพ็กเกจไปเป็น fixture

**สิ่งที่ห้ามใส่:**
- ห้าม commit, push หรือแนบแพ็กเกจ `.zip`, DBF/FPT, SQLite หรือไฟล์ export ใน Git/issue/PR
- README, issue, PR, commit message, log และภาพหน้าจอ **ต้องไม่มีค่าแถว** token รายแถว วันที่รายแถว ชื่อบุคคล/สหกรณ์ หรือพาธต้นทาง. รายงานได้เพียงชื่อตาราง/ฟิลด์ จำนวนรวม ผลผ่าน/ไม่ผ่าน เวลา และข้อจำกัด
- ภาพหน้าจอใช้ Dataset สังเคราะห์ หรือปิดข้อมูลก่อนแนบ
- ห้ามส่งข้อมูลจำกัดสิทธิ์ไปบริการ AI ภายนอก (AGENTS.md)
- ตรวจรับเครื่องตาม [Acceptance ฉบับอบรม](../training/docs/acceptance.md); `technical_status=passed` ของ Dataset ไม่ใช่การอนุญาตใช้ข้อมูล

## 9. Manifest ตัวอย่าง

`snapshot-manifest.json` ที่ root ของ repo อบรม เป็น **ทะเบียนบน `main`**: เพิ่มรายการต่อท้ายผ่าน PR `manifest/<tag>` **หลัง** ติดและ push tag แล้ว (§2.6). commit ที่ติด tag มีทะเบียนถึงรายการก่อนหน้าเท่านั้น จึงอ่านทะเบียนจาก `origin/main` เสมอ; ค่าต้นทางที่เชื่อถือของแต่ละ tag คือ annotation ของ tag และคำสั่งตรวจใน §2.6 เทียบสองแหล่งนี้. ค่าด้านล่างเป็น **ตัวอย่างทั้งหมด**

```json
{
  "manifest_version": "1",
  "main_repository": "Thichaz/cats-next",
  "training_repository": "example-org/cats-next-training",
  "releases": [
    {
      "training_tag": "training-v1.0.0-rc.1",
      "training_commit": "2222222222222222222222222222222222222222",
      "main_commit": "1111111111111111111111111111111111111111",
      "allowlist_sha256": "3333333333333333333333333333333333333333333333333333333333333333",
      "kind": "initial",
      "created_by": "Integration Lead",
      "privacy_review": "ผ่าน — Integration Lead, 2026-12-13",
      "tests_macos": "ผ่านทั้งสองโหมด",
      "dataset_package": {"dataset_id": "<DATASET_ID>", "sha256": "9999999999999999999999999999999999999999999999999999999999999999"},
      "windows_check": "ไม่ผ่าน — setup ล้ม (issue #1)",
      "status": "superseded"
    },
    {
      "training_tag": "training-v1.0.0",
      "training_commit": "5555555555555555555555555555555555555555",
      "main_commit": "4444444444444444444444444444444444444444",
      "allowlist_sha256": "3333333333333333333333333333333333333333333333333333333333333333",
      "kind": "initial",
      "previous_tag": "training-v1.0.0-rc.1",
      "privacy_review": "ผ่าน — Integration Lead, 2026-12-15",
      "tests_macos": "ผ่านทั้งสองโหมด",
      "dataset_package": {"dataset_id": "<DATASET_ID>", "sha256": "9999999999999999999999999999999999999999999999999999999999999999"},
      "windows_check": "ผ่าน — team-win, Windows 11, Python 3.12, 2026-12-15 (คู่กับแพ็กเกจข้างบน)",
      "status": "distributed"
    },
    {
      "training_tag": "training-v1.0.1",
      "training_commit": "7777777777777777777777777777777777777777",
      "main_commit": "6666666666666666666666666666666666666666",
      "kind": "hotfix",
      "previous_tag": "training-v1.0.0",
      "main_pull_request": "#<เลข PR ใน repo หลัก>",
      "training_pull_request": "#<เลข PR sync>",
      "windows_check": "ผ่าน — team-win, 2026-12-17",
      "requirements_changed": false,
      "status": "distributed"
    }
  ]
}
```

`allowlist_sha256` คำนวณจากไฟล์ allowlist ที่ `main_commit`: `git show <MAIN_SHA>:training/snapshot-allowlist.txt | shasum -a 256`. `training_commit` อ่านด้วย `git rev-parse '<tag>^{commit}'` หลังติด tag. `dataset_package` คือ Dataset ID และ SHA-256 ของแพ็กเกจที่ทดสอบคู่กับ tag นั้น (ไม่มีข้อมูลในทะเบียน มีเพียง ID และ hash); รายการแก้ด่วนที่ไม่เปลี่ยนแพ็กเกจละช่องนี้ได้. `status`: `candidate` (rc รอผล), `superseded` (rc ที่ถูกแทน), `distributed` (แจกแล้ว), `withdrawn` (ถูกย้อนตาม §3.6)

## 10. ไทม์ไลน์เป้าหมายและเงื่อนไขเลื่อน

| วันที่ | งาน | เงื่อนไขผ่าน |
|---|---|---|
| 12–13 ธ.ค. | ปิด review/งานค้างใน repo หลัก (§2.1), ตรวจข้อมูลอ่อนไหว (§2.2), PR allowlist (§2.3), สร้าง staging และทดสอบ (§2.4), สร้าง repo อบรม + `training-v1.0.0-rc.1` (§2.5–2.6) | working tree สะอาด, tests ผ่าน, privacy review ลงชื่อ, ยืนยันเจ้าของ repo/รายชื่อ (D01) |
| 14 ธ.ค. | ทีม Windows ทดลอง rc.1 จาก clone จริง คู่กับแพ็กเกจที่อนุมัติ (§2.7) | Acceptance 17 ข้อผ่าน รวม checksum, verifier, ความสัมพันธ์, ภาษาไทย, ความเร็ว และ Excel |
| 15 ธ.ค. | แก้ปัญหาใน repo หลัก (หรือผู้ถือข้อมูลออกแพ็กเกจใหม่) → `rc.2` → ทีม Windows ทดสอบคู่ใหม่ | rc ล่าสุดผ่านบน Windows คู่กับแพ็กเกจที่จะแจก |
| 16 ธ.ค. | ตรึง `training-v1.0.0` ที่ commit เดียวกับ rc ที่ผ่าน, manifest, checklist §12, go/no-go | ผู้กำกับโครงการอนุมัติ |
| 17–19 ธ.ค. | 10 ทีม clone และสร้าง branch จาก `training-v1.0.0` (§7.1); อัปเดตตาม §6 | — |

**เงื่อนไขเลื่อน:**

- ถึงเย็น 13 ธ.ค. งานค้างยังไม่ปิดหรือ privacy review ไม่ผ่าน → เลื่อนการทดลอง Windows ไป 15 ธ.ค. (ตัดรอบแก้เหลือหนึ่งรอบ) หรือคัด `<MAIN_SHA>` ที่ปิดแล้วก่อนหน้าโดยไม่รวมงานค้าง
- 15 ธ.ค. Windows ยังไม่ผ่าน → ไม่ติด `training-v1.0.0`; เลื่อนวันแจกทีละวันจนกว่า rc จะผ่าน หรือผู้กำกับโครงการตัดสินแจกเฉพาะส่วนที่ผ่านพร้อมรายการข้อจำกัด (เช่น ใช้ Dataset สังเคราะห์สำหรับพัฒนาโมดูล)
- แพ็กเกจ Dataset อบรมยังไม่ได้รับอนุมัติจากผู้ถือข้อมูล → ไม่ติด `training-v1.0.0` เป็นชุดแจกคู่ข้อมูล. ผู้กำกับโครงการเลือกได้ระหว่างเลื่อนวันแจก หรือแจกเฉพาะโค้ดพร้อมประกาศว่าใช้กรณีสำรอง (Dataset สังเคราะห์) จนกว่าจะออก rc คู่กับแพ็กเกจที่อนุมัติ
- พบข้อมูลจำกัดสิทธิ์ใน snapshot → หยุดทุกขั้น, ไม่แจก, สร้าง repo อบรมใหม่จาก snapshot ที่แก้แล้ว

## 11. สถานการณ์ตัวอย่าง

### (ก) แก้บั๊ก UI ใน repo หลักแล้วส่งให้ 11 ทีม

1. **[หลัก]** ผู้พัฒนาเปิด `fix/explorer-filter-reset` จาก `main`, แก้ `static/explorer.js` + เพิ่ม test, รัน tests สองโหมด, เปิด PR; Integration Lead review และ merge → `main` = `<MAIN_SHA>` (ตัวอย่าง `6666666…`)
2. **[อบรม-IL] → [หลัก]** §3.1: อ่าน `main-commit` จาก annotation ของ `training-v1.0.0`; `deleted.txt` ว่าง; `git diff --stat` แสดงเฉพาะ `static/explorer.js` และ test; สร้าง tar สำเร็จ
3. **[อบรม-IL]** §3.2: คำสั่งตรวจการแก้ไฟล์กลางตั้งแต่ `training-v1.0.0` ว่าง; สร้าง `sync/main-6666666`, `git diff --cached --name-status` แสดง `M static/explorer.js`, `M tests/test_data_explorer.py`
4. **[อบรม-IL]** §3.3–3.4: privacy grep ไม่พบ, tests ผ่าน, เปิด PR sync; เป็นแก้ด่วน (ทีมกรองข้อมูลไม่ได้)
5. **[ทีม-win]** ทดสอบ branch sync บน Windows ผ่าน, รายงานใน PR
6. **[อบรม-IL]** merge, ติด `training-v1.0.1` พร้อม annotation, จากนั้นเปิด PR `manifest/training-v1.0.1` และรันคำสั่งตรวจทะเบียน, ประกาศใน issue: "แก้ตัวกรอง Explorer; ไม่ต้อง pip install; รับอัปเดตตาม §6.3"
7. **[ทีม]** ทั้ง 10 ทีม + team-win รับ `main` ด้วย `git merge main` ใน branch ของตน; ทีมที่ยังไม่เริ่มสร้าง branch ใหม่จาก `training-v1.0.1`
8. ถ้าภายหลังพบว่าการแก้ทำให้หน้าอื่นเสีย → §3.6 revert PR sync, ติด `training-v1.0.2`, แก้ใหม่ใน repo หลัก

### (ข) ทีม 03 เติมความหมายดิกและทำโมดูล แล้วส่งกลับ repo หลัก

1. **[ทีม]** team-03 สร้าง `team-03/interest-check` จาก `training-v1.0.0` (§7.1); คัดลอก `module_template/` เป็น `audit_modules/loan/interest_check/` (ชื่อโมดูลตัวอย่าง); เขียน `docs/data-dictionary/proposals/team-03.json` สำหรับตารางที่ได้รับมอบหมาย (meaning + basis, ไม่มีตัวเลขหรือค่าแถว)
2. **[ทีม]** tests ผ่านบน Windows, commit เฉพาะ path ของทีม, เปิด PR เข้า `main` ของ repo อบรม พร้อมระบุกฎที่ใช้และสถานะ `รอยืนยัน`
3. ผู้ตรวจร่วม + Integration Lead review โค้ด/privacy; ผู้สอบบัญชีตรวจกฎหรือคงป้าย `รอยืนยัน`; Integration Lead merge แบบ merge commit → `<MERGE_SHA>` (ตัวอย่าง `8888888…`). ระหว่างนั้นทีม 05 แก้ `core/` ไฟล์เดียวกันใน PR อื่นที่ยังไม่อนุมัติให้เข้า repo หลัก
4. **[อบรม-IL] → [หลัก]** §4: สร้าง patch จาก `<MERGE_SHA>^1..<MERGE_SHA>` เฉพาะ `audit_modules/loan/interest_check` และ `docs/data-dictionary/proposals/team-03.json` — patch ไม่มีการแก้ของทีม 05; ตรวจรายชื่อไฟล์กับหน้า PR และอ่าน patch, นำเข้า branch `feat/from-training-pr-<เลข PR>` ใน repo หลัก, รัน tests สองโหมด, เปิด PR พร้อมอ้าง PR ต้นทาง, ผล tests, ผู้ยืนยันกฎ และสถานะความหมาย (`inferred`/`unknown`)
5. **[หลัก]** Integration Lead รวม proposals ของทีมเข้ากับข้อเสนออื่นด้วยมือ (ยังไม่มีเครื่องมือรวม) แล้วรันตัวสร้างดิกเป็นร่าง; ความหมายยังเป็น `inferred` จนกว่าผู้รับผิดชอบข้อมูลจะตัดสินในไฟล์ตัดสิน
6. sync รอบถัดไปไม่แตะโมดูลและ proposals ของทีมใน repo อบรม เพราะอยู่นอก allowlist; ถ้าต้องการให้โมดูลกลายเป็นส่วนของชุดอบรมกลาง ให้เพิ่ม path นั้นใน allowlist ผ่าน PR ใน repo หลัก

## 12. Checklist ก่อนแจก (`training-v1.0.0`)

- [ ] repo หลัก: ไม่มีงานค้างที่ตั้งใจรวม; `<MAIN_SHA>` ผ่าน tests ทั้งสองโหมด
- [ ] allowlist merge แล้วใน repo หลัก; ไม่มี path ที่ครอบโฟลเดอร์ทีม; ไม่มีช่องว่างในชื่อ path; `allowlist_sha256` บันทึกใน annotation แล้ว
- [ ] เงื่อนไขก่อน merge allowlist §2.3 ผ่าน (ลิงก์ exit 0, tests ใน staging, ผู้ตรวจอ่านเอกสารที่คัดครบ, ไม่พบชื่อชุดข้อมูลภายใน); เอกสารที่ทีมต้องใช้ (คู่มือนี้ §5, §7, Module Development, Getting Started) อยู่ในชุด
- [ ] ตรวจไฟล์/ข้อมูลอ่อนไหวใน repo หลักและใน staging ผ่าน (ไฟล์ข้อมูล, token, พาธ, credential, ยอดรวมข้อมูลจริงในเอกสาร) — ผู้ตรวจลงชื่อ
- [ ] repo อบรมเป็น private, ประวัติเริ่มจาก snapshot (ไม่ใช่ fork/mirror), เจ้าของบัญชียืนยันตาม D01
- [ ] ไฟล์เฉพาะ repo อบรม (README, AGENTS, CHANGELOG, manifest, proposals README) มาจาก `training/root-files/` และ CHANGELOG มีรายการของ tag ที่แจก
- [ ] `training_repository` ใน manifest เป็นชื่อที่ยืนยันแล้ว ใส่ก่อน commit snapshot แรก และตรงกับ repo ที่สร้างจริง (§2.5; คำสั่งตรวจ §2.6 แสดง "ตรง")
- [ ] แพ็กเกจ Dataset อบรมได้รับอนุมัติจากผู้ถือข้อมูล; Dataset ID และ SHA-256 ประกาศใน issue และบันทึกใน `dataset_package` ของทะเบียน; ZIP เป็น asset ของ Release (rc เป็น pre-release; final แนบ ZIP ไฟล์เดิม) ไม่อยู่ใน Git commit/issue
- [ ] บน Windows: checksum ตรง, รับแพ็กเกจผ่านหน้า `/datasets` ผ่าน (หรือ CLI สำรอง), verifier `passed`, `check-relationships` ผ่านครบ, หน้า Dataset/Explorer, ภาษาไทย, ความเร็ว และ CSV/XLSX ใน Excel ผ่านตาม Acceptance ฉบับอบรม
- [ ] annotation ของ `training-v1.0.0` และทุก rc มี `main-commit` และ `allowlist-sha256`
- [ ] ทะเบียน `snapshot-manifest.json` **บน `origin/main`** (ไม่ใช่ที่ tag) มีรายการ rc ทุกตัวและ `training-v1.0.0`; คำสั่งตรวจทะเบียน §2.6 แสดง "ตรง" ทุกรายการ (exit 0)
- [ ] ทีม Windows clone repo อบรมจริงที่ commit เดียวกับ `training-v1.0.0` และทดสอบคู่กับแพ็กเกจที่จะแจก: Acceptance 17 ข้อผ่าน (บันทึก SHA, SHA-256 ของแพ็กเกจ, Windows/Python/Excel version)
- [ ] tag `training-v1.0.0` ชี้ commit เดียวกับ **rc ล่าสุด** ที่ผ่านบน Windows (คำสั่ง §2.7) และ push แล้ว
- [ ] สิทธิ์: 11 ทีมได้สิทธิ์เฉพาะ repo อบรม; ทุกคนรับทราบกติกา §1 (ไม่ push `main`, ไม่ force push, ไม่ลบ tag)
- [ ] issue ประกาศ: tag, Dataset ID + SHA-256 ของแพ็กเกจ และลิงก์ Release ของ tag (ไม่แนบไฟล์), คำสั่ง §7.1, ช่องทางขอความช่วยเหลือ, รอบอัปเดต §6
- [ ] การแบ่งตาราง/ฟิลด์ดิกต่อทีม และโฟลเดอร์ `docs/data-dictionary/proposals/` พร้อม
- [ ] ทุกทีมได้แพ็กเกจไฟล์เดียวกับที่ทีม Windows ทดสอบ (SHA-256 ตรง) — หรือผู้กำกับโครงการบันทึกว่าแจกโค้ดพร้อมกรณีสำรอง
- [ ] ผู้กำกับโครงการอนุมัติ go/no-go
