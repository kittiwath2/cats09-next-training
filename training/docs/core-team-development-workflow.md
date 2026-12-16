# ขั้นตอนทำงานของทีมใน repo อบรม: ตั้งแต่ก่อนวันอบรมจนส่ง PR

คู่มือนี้ใช้กับ 10 ทีมและทีม Windows หลังติดตั้งตาม [คู่มือติดตั้งและตรวจรับสำหรับ Core Team](core-team-setup.md) แล้ว. แบ่งเป็นสองส่วน:

- **ช่วงที่ 1–5:** ทำอะไรเมื่อไร ตั้งแต่ก่อนวันอบรมจนส่ง PR พร้อมตัวอย่างงานหนึ่งชิ้น
- **ข้อ 1–9:** ขั้นตอน Git ที่ช่วงต่าง ๆ อ้างถึง

รายละเอียดคำสั่ง Git อยู่ใน [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) หัวข้อ 6.3 (รับ `main` ใหม่) และหัวข้อ 7 (clone, commit, push, PR). คำสั่งทั้งหมดรันใน Command Prompt ที่ `C:\work\cats-next-training`. ในคู่มือนี้ `<TEAM_BRANCH>` คือ branch ของทีม เช่น `team-03/interest-check` หรือ `team-win/acceptance`

## ช่วงที่ 1: ก่อนวันอบรม — ติดตั้งและตรวจรับเท่านั้น

1. ทำตาม [คู่มือติดตั้งและตรวจรับ](core-team-setup.md) ข้อ 1–8: Setup, tests, รับแพ็กเกจ, ตรวจรับ และรายงานผลใน issue
2. **ยังไม่เริ่มแก้โมดูล** และไม่สร้างไฟล์ใน `audit_modules\`
3. branch `core/setup-check` ใช้ตรวจการติดตั้งเท่านั้น. ปล่อยไว้โดยไม่มี commit และ `git status --short` ต้องว่าง

## ช่วงที่ 2: เริ่มงานในวันอบรม

1. **ตรวจประกาศล่าสุด** (ข้อ 2): tag ที่ใช้, Dataset ID และ SHA-256 ของแพ็กเกจ. ถ้าแพ็กเกจเปลี่ยนจากที่ติดตั้งไว้ ให้ทำข้อ 5 ก่อน
2. **รับ issue ที่มอบหมาย:** อ่านงาน ไฟล์ที่ทีมแก้ได้ ไฟล์กลางที่อนุญาต (ถ้ามี) และชื่อ branch ที่ให้ใช้
3. **สร้าง branch ทีมจาก tag ที่กำหนด** (ไม่ใช้ `core/setup-check` เป็น branch พัฒนา):

    ```bat
    cd /d C:\work\cats-next-training
    git status --short
    git fetch origin --tags
    git switch -c team-03/<งาน> <TAG>
    git describe --tags
    ```

    - `git status --short` ต้องว่างก่อนสร้าง branch
    - `git describe --tags` ต้องแสดง tag ที่ประกาศ
4. **รัน tests สองโหมด** (ข้อ 6) ก่อนแก้ไฟล์แรก

## ช่วงที่ 3: พัฒนา

1. **อ่านก่อนเขียน:**
    - ดิกฉบับอบรม `docs\data-dictionary\mem-loan-1.9.md` สำหรับตาราง/ฟิลด์ที่ issue ระบุ. รายการที่ยังเป็น `unknown` หรือ `inferred` ห้ามตีความเอง
    - ข้อจำกัดของงานใน issue และ [Module Development](../../docs/module-development.md)
2. **สร้างโมดูลจาก `module_template\`** ตามคู่มือโมดูล: คัดลอกไปที่ `audit_modules\<category>\<module_folder>\` แก้ `manifest.json` ให้ `id`/`route` ไม่ซ้ำ และเปลี่ยนชื่อ `Blueprint` ใน `routes.py`. Antigravity skill `cats-module-starter` ช่วยขั้นนี้ได้
3. **เขียนกฎและ tests ด้วยข้อมูลสังเคราะห์ก่อน:**
    - กฎใน `audit_logic.py` ผ่าน `AuditContext` แบบอ่านอย่างเดียว (skill `cats-audit-logic`)
    - หน้าแสดงผลใน `templates\index.html` (skill `cats-module-ui`)
    - tests ครอบคลุมกรณีปกติ ผิดปกติ ขอบเขต และ `insufficient_data` โดย fixture เป็นข้อมูลสังเคราะห์
    - กฎที่ผู้สอบบัญชียังไม่ยืนยันให้เขียน `รอยืนยัน` และคืน `insufficient_data`
    - ดูการใช้ skills ทั้ง 5 ตัวใน [คู่มือ Antigravity Skills](../../docs/antigravity-workshop.md)
4. **คนตรวจผลกับแพ็กเกจอบรมในเครื่อง:**
    - เปิดแอป เลือก Dataset อบรม แล้วรันโมดูล
    - จดเฉพาะสถานะ จำนวน และเวลา
    - **ห้ามคัดลอกค่าแถวหรือภาพหน้าจอผลลัพธ์ไปให้ AI, issue หรือ PR**. agent ทำงานกับข้อมูลสังเคราะห์และ tests เท่านั้น
5. **commit งานเป็นระยะใน branch ทีม** ตามข้อ 9 ขั้น 2–3 (stage เฉพาะ path ของทีม)

## ช่วงที่ 4: ส่งงาน

1. อัปเดต `README.md` ของโมดูลให้ครบตาม [Module Development](../../docs/module-development.md): วัตถุประสงค์ ระบบที่รองรับ ตาราง/ฟิลด์พร้อมแหล่งยืนยัน กฎ วิธีทดสอบ ข้อจำกัด และผู้รับผิดชอบ
2. ทำข้อ 9 ครบ: tests และ diff → stage และตรวจไฟล์ เนื้อหา และ binary → commit → รับ `main` → tests ซ้ำ → push และเปิด PR. skill `cats-pre-pr-check` ช่วยตรวจได้
3. **แก้ตาม review:** แก้ใน branch เดิม commit แล้ว push. PR อัปเดตเอง ไม่ต้องเปิด PR ใหม่
4. **ทีมไม่ merge เอง.** Integration Lead เป็นผู้ merge หลัง review ผ่าน

## ช่วงที่ 5: มีอัปเดตระหว่างทำงาน

เมื่อ Integration Lead ประกาศ tag หรือแพ็กเกจใหม่ระหว่างที่ทีมยังทำงานอยู่:

1. commit งานที่ค้าง (ข้อ 7) ให้ working tree ว่าง
2. รับ `main` เข้า branch ทีมด้วย merge (ข้อ 3–4). ห้ามสร้าง branch ใหม่จาก tag ใหม่
3. ทำตามประกาศ (ข้อ 5) และรัน tests สองโหมดซ้ำ (ข้อ 6)
4. **ตรวจคู่ tag และแพ็กเกจ:**
    - `git describe --tags` มี tag ที่ประกาศล่าสุด
    - หน้า **ชุดข้อมูล** แสดง Dataset ID ตรงกับที่ประกาศคู่กับ tag นั้น
    - ถ้าไม่ตรง ให้หยุดและแจ้ง Integration Lead

## ตัวอย่างงานหนึ่งชิ้น: issue → branch → โมดูล → tests → PR

ตัวอย่างนี้ใช้ชื่อสมมติ. ตาราง ฟิลด์ และกฎจริงต้องมาจาก issue และดิกฉบับอบรมเท่านั้น

1. **issue:** Integration Lead มอบงาน "team-03: ตรวจดอกเบี้ย" ระบุหมวด `loan`, ตาราง/ฟิลด์ `<ตาราง>.<ฟิลด์>` จากดิก, เงื่อนไขจากผู้สอบบัญชี (หรือ `รอยืนยัน`) และ branch `team-03/interest-check`
2. **branch:**

    ```bat
    git fetch origin --tags
    git switch -c team-03/interest-check <TAG>
    ```

3. **โมดูล:** คัดลอกแม่แบบ (ไม่คัด `__pycache__`)

    ```bat
    if not exist audit_modules\loan mkdir audit_modules\loan
    if not exist audit_modules\loan\__init__.py type nul > audit_modules\loan\__init__.py
    robocopy module_template audit_modules\loan\interest_check /E /XD __pycache__
    ```

    `robocopy` จบด้วย exit code 1 เมื่อคัดลอกสำเร็จ ซึ่งถือว่าปกติ. จากนั้นแก้:

    - `manifest.json`: `"id": "team03-interest-check"`, `"category": "loan"`, `"route": "/audit/loan/team03-interest-check"`, `"enabled": true`
    - `routes.py`: `Blueprint("team03_interest_check", __name__)`
4. **tests:** เพิ่มกรณีใน `audit_modules\loan\interest_check\tests\test_logic.py` ด้วยข้อมูลสังเคราะห์ แล้วรัน tests ของโมดูลและทั้งชุดสองโหมด:

    ```bat
    .venv\Scripts\python.exe -m pytest -q audit_modules\loan\interest_check
    .venv\Scripts\python.exe -m pytest -q
    .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
    ```

    restart แอปแล้วตรวจหน้า **สถานะโมดูล** ว่าโมดูลขึ้น **โหลดแล้ว**. คนในทีมรันโมดูลกับ Dataset อบรมแล้วจดเฉพาะสถานะและจำนวน
5. **PR:** อัปเดต `audit_modules\loan\interest_check\README.md` แล้วทำข้อ 9:

    ```bat
    git add audit_modules\loan\__init__.py audit_modules\loan\interest_check
    ```

    ตรวจรายชื่อ เนื้อหา และ binary ตามข้อ 9 → commit → รับ `main` → tests ซ้ำ → push → เปิด PR ตามคู่มือสองเรโปหัวข้อ 7.2

---

## 1. สองกรณีที่ต้องแยกกัน

| กรณี | ทำอย่างไร | ทำเมื่อไร |
|---|---|---|
| **ครั้งแรก** | สร้าง branch ทีมจาก **tag ที่ประกาศ**: `git switch -c <TEAM_BRANCH> <TAG>` (ช่วงที่ 2 หรือคู่มือสองเรโปหัวข้อ 7.1) | ครั้งเดียวต่องานหนึ่งชิ้น ในวันอบรม |
| **branch ที่ทำงานอยู่** | รับการเปลี่ยนแปลงจาก `main` ด้วย **merge** ตามข้อ 2–6 ของคู่มือนี้ | ทุกครั้งที่ Integration Lead ประกาศรุ่นใหม่ ทุกเช้าก่อนเริ่มงาน และก่อนเปิด PR |

**ห้าม:**

- พัฒนาบน `main` หรือ commit ลง `main` โดยตรง
- `git switch <TAG>` แล้วแก้ไฟล์ต่อ. tag เป็นจุดอ้างอิง ไม่ใช่ที่ทำงาน
- สร้าง branch ใหม่จาก tag ใหม่เพื่อหนีงานเดิม
- `git rebase`, `git push --force` หรือ `git reset --hard` เพื่อแก้ปัญหา

## 2. ตรวจประกาศจาก Integration Lead

อ่าน issue ประกาศรุ่นหรืองานใน repo `Thichaz/cats-next-training` ก่อนทุกครั้ง. จดค่าต่อไปนี้:

- tag ใหม่ (ถ้ามี) และสรุปสิ่งที่เปลี่ยน
- `requirements.txt` เปลี่ยนหรือไม่
- แพ็กเกจ Dataset เปลี่ยนหรือไม่ (Dataset ID และ SHA-256 ใหม่)
- งานและไฟล์ที่ทีมได้รับมอบหมาย และไฟล์กลางที่อนุญาตให้แก้ (ถ้ามี)

## 3. ตรวจว่า working tree สะอาด

```bat
cd /d C:\work\cats-next-training
git branch --show-current
git status --short
```

- บรรทัดแรกต้องเป็น `<TEAM_BRANCH>`. ถ้าเป็นชื่ออื่น ให้ `git switch <TEAM_BRANCH>` ก่อน
- `git status --short` ต้อง **ไม่มีผลลัพธ์**. ถ้ามี แปลว่ามีงานค้าง: หยุดและทำข้อ 7 ก่อน

## 4. รับรุ่นใหม่เข้า branch ทีม

```bat
git fetch origin --tags
git switch main
git pull --ff-only
git switch <TEAM_BRANCH>
git merge --no-edit main
```

- `git merge --no-edit main` เหมือน `git merge main` แต่ไม่เปิดโปรแกรมแก้ข้อความ commit
- **รับครบเมื่อ:**
    - `git pull --ff-only` และ `git merge --no-edit main` จบโดยไม่มี `fatal`, `error` หรือ `CONFLICT`. ข้อความที่ถือว่าสำเร็จมีได้หลายแบบ เช่น `Already up to date.`, `Fast-forward` หรือ `Merge made by ...`
    - branch ทีมมี `main` เป็นบรรพบุรุษ ตรวจด้วยคำสั่งนี้ ต้องพิมพ์ `main-included`:

        ```bat
        git merge-base --is-ancestor main HEAD && echo main-included
        ```

- `git pull --ff-only` แจ้ง `Not possible to fast-forward`: แปลว่า `main` ในเครื่องมี commit ที่ไม่ได้อยู่บน GitHub. หยุด **ห้าม force push** และไม่ต้องทำตาม hint ของ git ที่แนะนำ `git merge --no-ff` หรือ `git rebase` แล้วแจ้ง Integration Lead
- ขึ้น `CONFLICT` หรือ `Automatic merge failed`: หยุดและทำข้อ 8

จดรุ่นที่ใช้ไว้ในรายงาน:

```bat
git describe --tags
git log --oneline -3
```

`git describe --tags` แสดง tag ล่าสุดที่ branch มี เช่น `training-v1.0.1-3-g1234abc` (ตัวเลขต่อท้ายคือจำนวน commit หลัง tag). ใช้จดรุ่นได้ แต่ **ไม่ใช่หลักฐานเดียวว่ารับ `main` ล่าสุดแล้ว** เพราะ commit ที่ยังไม่ติด tag ไม่แสดงเป็นชื่อ. หลักฐานคือผลสำเร็จของ `git pull --ff-only` และ `git merge --no-edit main` ด้านบน

## 5. ทำตามประกาศเมื่อมีการเปลี่ยน

- `requirements.txt` เปลี่ยน: `.venv\Scripts\python.exe -m pip install -r requirements.txt`
- แพ็กเกจ Dataset เปลี่ยน (Dataset ID และ SHA-256 ใหม่):
    1. ดาวน์โหลดแพ็กเกจใหม่จาก **Assets** ของ Release ของ tag ที่ประกาศ แล้วติดตั้งตาม [รับและตรวจแพ็กเกจ](dataset-package.md) ข้อ 2–5
    2. ตรวจให้ผ่านครบ: SHA-256 ตรง, รับเข้าระบบสำเร็จ, `technical_status=passed` และ `ความสัมพันธ์ผ่าน N/N`
    3. **หลังชุดใหม่ผ่านแล้วเท่านั้น** จึงลบ Dataset เดิมตามที่ Integration Lead ประกาศ ([รับและตรวจแพ็กเกจ](dataset-package.md) ข้อ 7). ถ้าชุดใหม่ไม่ผ่าน ให้เก็บชุดเดิมไว้ใช้ต่อแล้วแจ้ง Integration Lead
- แพ็กเกจไม่เปลี่ยน: รัน `importers.foxpro.verify` และ `check-relationships` ซ้ำตาม [คู่มือติดตั้ง](core-team-setup.md) ข้อ 6.5

## 6. รัน tests สองโหมดก่อนเริ่มแก้งาน

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --import-mode=importlib
```

- ทั้งสองโหมดต้องผ่าน จึงเริ่มแก้งานได้
- ถ้าล้ม ห้ามแก้ไฟล์กลางเพื่อให้ผ่าน. แจ้งใน issue พร้อมชื่อ test, traceback, Python version และผล `git describe --tags`
- ถ้า branch ทีมเคย push แล้ว ให้ `git push` เพื่อให้ PR ที่เปิดอยู่เห็นผล merge

## 7. กรณีมีงานค้าง (ก่อนข้อ 4)

ดูว่ามีไฟล์อะไรค้าง:

```bat
git status --short
```

| สิ่งที่ค้าง | วิธีจัดการ |
|---|---|
| ไฟล์ในขอบเขตงานของทีม | commit ใน branch ทีมก่อน: `git add <path ของทีม>` แล้ว `git commit -m "team-03: wip ..."` |
| ไฟล์กลางที่ไม่ได้รับอนุญาตให้แก้ | ห้าม commit. ดูการแก้ด้วย `git diff <ไฟล์>` แล้วย้ายงานไปไว้ในโฟลเดอร์ทีม หรือยกเลิกการแก้ด้วย `git restore <ไฟล์>` (ยกเลิกแล้วเอาคืนไม่ได้). ไม่แน่ใจให้ถาม Integration Lead |
| ไฟล์ที่ไม่ควรอยู่ใน Git เช่น export, `.zip`, log | ห้าม `git add`. ย้ายออกนอกโฟลเดอร์ repo หรือลบ |

จากนั้นกลับไปข้อ 3. `git status --short` ต้องไม่มีผลลัพธ์ก่อนทำข้อ 4

## 8. กรณี merge conflict

```bat
git status
```

ไฟล์ที่ขัดแย้งจะขึ้นเป็น `both modified`

- **ขัดแย้งเฉพาะไฟล์ของทีม:** แก้ในไฟล์ให้เหลือเนื้อหาที่ถูกต้อง แล้ว `git add <ไฟล์>` และ `git commit --no-edit`. จากนั้นทำข้อ 6
- **ขัดแย้งในไฟล์กลาง:** ห้ามแก้ไฟล์กลางเอง. ถ้าแน่ใจว่าทีมไม่ได้ตั้งใจแก้ไฟล์นั้น ให้ใช้ฉบับจาก `main` ตามคู่มือสองเรโปหัวข้อ 6.3. ถ้าไม่แน่ใจ ยกเลิก merge แล้วแจ้ง Integration Lead พร้อมรายชื่อไฟล์ (ไม่ต้องแนบเนื้อหา):

```bat
git merge --abort
git status --short
```

หลัง `git merge --abort` branch ทีมจะกลับไปเป็นเหมือนก่อน merge. ห้ามใช้ force push, `git reset --hard` หรือลบ branch แล้วสร้างใหม่จาก tag เพื่อเลี่ยง conflict

## 9. ก่อนเปิด PR

ทำตามลำดับนี้. working tree จะว่างได้ก็ต่อเมื่อ commit งานของทีมแล้ว จึงรับ `main` หลัง commit

1. **ทดสอบและตรวจ diff ของงาน:** รัน tests สองโหมด (ข้อ 6) แล้วดูว่าแก้อะไรไปบ้าง:

    ```bat
    git status --short
    git diff
    ```

2. **stage เฉพาะงานทีมแล้วตรวจ:** ใช้ `git add <path ของทีม>` (ไม่ใช้ `git add .`) แล้วดูรายการที่จะ commit:

    ```bat
    git diff --cached --name-only
    ```

    เมื่อรายชื่อไฟล์ปลอดภัยแล้ว ให้ตรวจ **เนื้อหา** ที่จะ commit ทั้งหมด รวมถึงไฟล์ที่เคย stage ไว้ก่อนหน้า:

    ```bat
    git diff --cached
    git diff --cached --check
    ```

    - `git diff --cached` แสดงการเปลี่ยนแปลงของ **ไฟล์ข้อความ** ที่จะเข้า commit. ไฟล์ภาพ PDF และไฟล์ binary อื่นจะขึ้นเพียง `Binary files ... differ` โดยไม่แสดงเนื้อหา จึงต้องเปิดดูเองตามขั้นถัดไป. อ่านส่วนที่เป็นข้อความให้ครบ ถ้ามีสิ่งที่ไม่ควรส่ง ให้เอาไฟล์นั้นออกจาก stage ด้วย `git restore --staged <ไฟล์>` แล้วแก้ก่อน
    - `git diff --cached --check` ต้อง **ไม่มีผลลัพธ์**. ถ้าแสดงบรรทัด แปลว่ามีช่องว่างท้ายบรรทัดหรือเครื่องหมาย conflict ค้าง ให้แก้แล้ว `git add` ใหม่

    ตรวจ **ไฟล์ binary** ที่ stage:

    ```bat
    git diff --cached --numstat
    ```

    - ไฟล์ binary แสดงเป็น `-` ในสองคอลัมน์แรก เช่น `-	-	audit_modules/.../file.xlsx`
    - งานโมดูลปกติไม่ควรมีไฟล์ binary. ถ้ามี ให้ `git restore --staged <ไฟล์>` เว้นแต่ Integration Lead อนุญาตใน issue
    - `--numstat` บอกได้เพียงว่ามีไฟล์ binary แต่ไม่บอกว่าในไฟล์มีอะไร. **ภาพหรือ PDF ทุกไฟล์ที่ได้รับอนุญาตให้ stage ต้องเปิดตรวจเนื้อหาก่อน commit** ทีละไฟล์:

        ```bat
        git diff --name-only -- <ไฟล์>
        start "" "<ไฟล์>"
        ```

        - บรรทัดแรกต้อง **ไม่มีผลลัพธ์** แปลว่าไฟล์ในโฟลเดอร์ตรงกับฉบับที่ stage ไว้ จึงเป็นไฟล์เดียวกับที่จะเข้า commit. ถ้ามีผลลัพธ์ ให้ `git add <ไฟล์>` ใหม่หรือเอาออกจาก stage ก่อน แล้วตรวจอีกครั้ง
        - `start` เปิดไฟล์ด้วยโปรแกรมเริ่มต้นของ Windows. ดูให้ครบทุกหน้า: ต้องเป็นข้อมูลสังเคราะห์หรือหน้าที่ไม่มีข้อมูล ไม่มีค่าจากแพ็กเกจอบรม ชื่อบุคคล/สหกรณ์ รหัสจากคอนโซล หรือ path ส่วนตัว
        - ถ้าพบสิ่งที่ไม่ควรส่ง ให้ `git restore --staged <ไฟล์>` แล้วแก้หรือถ่ายภาพใหม่ด้วยข้อมูลสังเคราะห์

    - **ขอบเขตงาน:** มีเฉพาะโฟลเดอร์/ไฟล์ที่ทีมได้รับมอบหมาย เช่น โฟลเดอร์โมดูลของทีมหรือ `docs\data-dictionary\proposals\team-NN.json`. ไฟล์กลางมีได้เฉพาะที่ Integration Lead อนุญาตใน issue
    - **ข้อมูลอ่อนไหว:** ไม่มี DBF/FPT, SQLite, CSV/XLSX, log, `.zip`, `local_data\`, `.env` หรือ key. ไม่มีค่าจากแพ็กเกจในโค้ด tests README หรือคำอธิบาย PR. fixture ใน tests เป็นข้อมูลสังเคราะห์
    - โมดูลของทีมมี tests ของตัวเองตาม [Module Development](../../docs/module-development.md)

3. **commit:** `git commit -m "team-03: <สิ่งที่ทำ>"`
4. **ตรวจ working tree ว่าง:** `git status --short` ต้องไม่มีผลลัพธ์. ถ้ายังมีไฟล์ค้าง ให้จัดการตามข้อ 7
5. **รับ `main` ล่าสุด:** ทำข้อ 4 (และข้อ 5 ถ้ามีประกาศ). ถ้า conflict ทำข้อ 8
6. **ทดสอบซ้ำ:** รัน tests สองโหมดอีกครั้งหลัง merge (ข้อ 6)
7. **push และเปิด PR:** ตามคู่มือสองเรโปหัวข้อ 7.2. ในคำอธิบาย PR ให้ระบุไฟล์ที่แก้ ผล tests และประเด็นค้าง. ห้าม merge เอง

## Checklist ก่อนส่ง PR

- [ ] ทำงานใน `team-NN/<งาน>` ที่สร้างจาก tag ที่ประกาศ ไม่ใช่ `core/setup-check`, `main` หรือ tag
- [ ] รับ `main` ล่าสุดแล้ว: pull/merge สำเร็จ และ `git merge-base --is-ancestor main HEAD` ผ่าน
- [ ] tag และแพ็กเกจในเครื่องเป็นคู่ที่ประกาศ
- [ ] tests สองโหมดผ่านหลัง merge ครั้งสุดท้าย
- [ ] ไฟล์ที่ stage อยู่ในขอบเขตทีมเท่านั้น และตรวจ `git diff --cached`, `--check`, `--numstat` แล้ว
- [ ] เปิดตรวจภาพ/PDF ทุกไฟล์ที่ได้รับอนุญาตให้ stage แล้ว (ฉบับเดียวกับที่ stage)
- [ ] ไม่มีข้อมูลจริง ค่าจากแพ็กเกจ ภาพหน้าจอผลลัพธ์ หรือไฟล์ binary ที่ไม่ได้รับอนุญาต
- [ ] `README.md` ของโมดูลครบ และกฎที่ยังไม่ยืนยันเขียน `รอยืนยัน`
- [ ] คำอธิบาย PR มีไฟล์ที่แก้ ผล tests และประเด็นค้าง. ทีมไม่ merge เอง

## ลิงก์

- [คู่มือติดตั้งและตรวจรับสำหรับ Core Team](core-team-setup.md)
- [คู่มือบริหารสองเรโป](../../docs/workshop-two-repo-workflow.md) หัวข้อ 6.3 และ 7
- [Module Development](../../docs/module-development.md)
- [คู่มือ Antigravity Skills](../../docs/antigravity-workshop.md)
- [AGENTS.md](../../AGENTS.md)
- [คู่มือทดสอบ](testing.md)
- [AI & Data Governance](ai-governance.md)
