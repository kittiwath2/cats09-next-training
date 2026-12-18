"""Synthetic tests for the contract-movement report."""
import sqlite3
from io import BytesIO
from types import SimpleNamespace

from openpyxl import load_workbook

from core.data_access import AuditContext
from core.dataset_manager import DatasetInfo
from ..audit_logic import run_contract_closing_report, run_movement_report, run_opening_balance_report, run_workpaper_report
from ..workpaper_exports import build_pdf, build_xlsx
from ..contract_closing_exports import build_pdf as build_closing_pdf, build_xlsx as build_closing_xlsx


def _context(tmp_path):
    path = tmp_path / "synthetic.sqlite"
    db = sqlite3.connect(path)
    db.executescript("""
      CREATE TABLE t_contract_d (CONTRACTID TEXT, MEMBERID TEXT, TRANDATE TEXT, TRANYMD TEXT, TRANTYPE TEXT, YEARID TEXT, REFERID TEXT, DUEAMT TEXT, BALANCEAMT TEXT, INTDUE TEXT, INTOVERDUE TEXT, FEEDUE TEXT, FEEOVERDUE TEXT, ISSTATUS TEXT, LINEID INTEGER);
      CREATE TABLE t_contract (CONTRACTID TEXT, MEMBERID TEXT, LOANID TEXT, BALANCEAMT TEXT, INTDUE TEXT, INTOVERDUE TEXT, FEEDUE TEXT, FEEOVERDUE TEXT, ISSTATUS TEXT);
      CREATE TABLE t_contract_due (CONTRACTID TEXT, DUEID TEXT, DUEDATE TEXT, DUEYMD TEXT, DUEAMT TEXT, BALANCEDUE TEXT, INTDUE TEXT, FEEDUE TEXT, FEEOVERDUE TEXT, ISSTATUS TEXT);
      CREATE TABLE m_loan (LOANID TEXT, LOANNAME TEXT, LOANTYPE TEXT);
      CREATE TABLE member (MEMBC TEXT, PRECODE TEXT, MEMBN TEXT, MEMBS TEXT);
      CREATE TABLE Prename (PRECODE TEXT, MEMBP TEXT);
      CREATE TABLE T_recpay (RECPAYID TEXT, NOTE TEXT);
      INSERT INTO t_contract_d VALUES ('contract-1','member-1','01042556','25560401','PAL','2556','receipt-1','100','100','0','0','0','0','Y',1);
      INSERT INTO t_contract_d VALUES ('contract-1','member-1','02042556','25560402','REL','2556','receipt-2','20','80','3','2','1','1','Y',2);
      INSERT INTO t_contract VALUES ('contract-1','member-1','loan-1','80','5','0','2','0','Y');
      INSERT INTO t_contract_due VALUES ('contract-1','due-1','01042557','25570401','30','30','3','0','0','Y');
      INSERT INTO t_contract_due VALUES ('contract-1','due-2','01042559','25590401','50','50','2','0','0','Y');
      INSERT INTO m_loan VALUES ('loan-1','Synthetic loan','long-term');
      INSERT INTO member VALUES ('member-1','01','First','Last');
      INSERT INTO Prename VALUES ('01','Mr.');
      INSERT INTO T_recpay VALUES ('receipt-1','synthetic note');
    """)
    db.close()
    return AuditContext(DatasetInfo("synthetic", "Synthetic", "synthetic-demo", "now", "snapshot", {}, {}, path))


def test_contract_movement_report_uses_tranymd_and_reference_receipt(tmp_path):
    report = run_movement_report(_context(tmp_path), "01042556", "30042556")
    assert report.result.status == "completed_no_exception"
    assert [row["balance_amount"] for row in report.rows] == [100, 80]
    assert report.rows[0]["note"] == "synthetic note"
    assert report.rows[1]["interest_amount"] == 5
    assert report.rows[1]["fee_amount"] == 2
    assert report.contract_summaries[0]["opening_balance"] == 0
    assert report.contract_summaries[0]["increase_amount"] == 100
    assert report.contract_summaries[0]["repayment_amount"] == 20
    assert report.contract_summaries[0]["closing_balance"] == 80
    assert report.loan_summaries[0]["contract_count"] == 1
    assert report.loan_summaries[0]["loan_type"] == "long-term"
    assert report.loan_summaries[0]["loan_id"] == "loan-1"


def test_contract_and_member_filters_are_parameterized(tmp_path):
    report = run_movement_report(_context(tmp_path), "01042556", "30042556", contract_id="other")
    assert report.result.status == "insufficient_data"
    assert report.result.parameters["diagnostics"] == {"total_in_period": 2, "status_y_count": 2, "filter_match_count": 0}


def test_detail_search_matches_displayed_name(tmp_path):
    report = run_movement_report(_context(tmp_path), "01042556", "30042556", search="first")
    assert len(report.rows) == 2


def test_workpaper_groups_contract_due_and_payment_by_loan(tmp_path):
    report = run_workpaper_report(_context(tmp_path), "01042556", "31032557", "2556")
    assert report.result.status == "completed_no_exception"
    row = report.rows[0]
    assert row["loan_name"] == "Synthetic loan"
    assert row["debtor_member_count"] == 1
    assert row["overdue_principal"] == 0
    assert row["next_year_principal"] == 30
    assert row["long_term_principal"] == 50
    assert row["due_in_year"] == 0
    assert row["paid_early"] == 100
    assert report.rows[-1]["loan_name"] == "รวมทั้งสิ้น"


def test_opening_balance_uses_latest_active_transaction_per_contract(tmp_path):
    report = run_opening_balance_report(_context(tmp_path), "2556")
    assert report.result.status == "completed_no_exception"
    assert len(report.rows) == 1
    row = report.rows[0]
    assert row["loan_id"] == "loan-1"
    assert row["loan_name"] == "Synthetic loan"
    assert row["system_opening_amount"] == 80


def test_opening_balance_requires_previous_year(tmp_path):
    report = run_opening_balance_report(_context(tmp_path), "")
    assert report.result.status == "insufficient_data"


def test_report_pages_render_with_selected_synthetic_dataset(tmp_path, monkeypatch):
    from app import create_app
    from .. import routes

    context = _context(tmp_path)
    application = create_app({"TESTING": True, "DATASETS_ROOT": tmp_path / "datasets"})
    monkeypatch.setattr(routes, "_selected_dataset", lambda: (None, context.dataset))
    monkeypatch.setattr(routes, "get_audit_context", lambda manager, dataset_id: context)
    client = application.test_client()
    with client.session_transaction() as state:
        state["loan_movement_workpaper_period"] = {"year_id": "2556", "start_date": "01042556", "end_date": "30042556"}
    base = "/audit/loan/movement-workpaper/"
    for key in ("movement", "workpaper", "contract-closing", "opening-balance"):
        response = client.get(base + key)
        assert response.status_code == 200, key
        assert "สถานะ:" in response.get_data(as_text=True), key
    assert "contract-1" in client.get(base + "movement").get_data(as_text=True)
    assert "Synthetic loan" in client.get(base + "workpaper").get_data(as_text=True)


def test_report_period_calendar_input_preserves_buddhist_era_storage(tmp_path, monkeypatch):
    from app import create_app
    from .. import routes

    application = create_app({"TESTING": True, "DATASETS_ROOT": tmp_path / "datasets"})
    monkeypatch.setattr(routes, "_selected_dataset", lambda: (None, None))
    client = application.test_client()
    response = client.post("/audit/loan/movement-workpaper/period", data={"year_id": "2567", "start_date": "01/01/2567", "end_date": "31/12/2567"})
    assert response.status_code == 302
    with client.session_transaction() as state:
        assert state["loan_movement_workpaper_period"] == {"year_id": "2567", "start_date": "01012567", "end_date": "31122567"}
    page = client.get("/audit/loan/movement-workpaper/")
    assert 'name="start_date" value="01/01/2567"' in page.get_data(as_text=True)


def test_opening_balance_status_filter_keeps_only_selected_status(tmp_path, monkeypatch):
    from app import create_app
    from .. import routes

    context = _context(tmp_path)
    application = create_app({"TESTING": True, "DATASETS_ROOT": tmp_path / "datasets"})
    monkeypatch.setattr(routes, "_selected_dataset", lambda: (None, context.dataset))
    monkeypatch.setattr(routes, "get_audit_context", lambda manager, dataset_id: context)
    client = application.test_client()
    with client.session_transaction() as state:
        state["loan_movement_workpaper_period"] = {"year_id": "2556", "start_date": "01042556", "end_date": "30042556"}

    base = "/audit/loan/movement-workpaper/opening-balance"
    matching = client.get(base, query_string={"run": "1", "opening_status": "โผล่ในงวดปัจจุบัน"})
    assert matching.status_code == 200
    assert "contract-1" in matching.get_data(as_text=True)
    assert 'value="โผล่ในงวดปัจจุบัน" selected' in matching.get_data(as_text=True)
    exported = client.get(base + "/export/xlsx", query_string={"year_id": "2556", "prev_year_id": "2555", "opening_status": "โผล่ในงวดปัจจุบัน"})
    assert exported.status_code == 200
    assert exported.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    workbook = load_workbook(BytesIO(exported.data), data_only=True)
    assert workbook.active["A2"].value == "เลขสัญญา"
    assert workbook.active["A3"].value == "contract-1"

    no_match = client.get(base, query_string={"run": "1", "opening_status": "ถูกต้อง"})
    assert no_match.status_code == 200
    assert "contract-1" not in no_match.get_data(as_text=True)
    assert "ไม่พบรายการที่มีสถานะตามตัวกรองที่เลือก" in no_match.get_data(as_text=True)


def test_opening_balance_uses_only_confirmed_screen_fields(tmp_path):
    path = tmp_path / "opening-balance.sqlite"
    db = sqlite3.connect(path)
    db.executescript("""
      CREATE TABLE t_contract_d (CONTRACTID TEXT, BALANCEAMT TEXT, TRANYMD TEXT, LINEID INTEGER, YEARID TEXT, ISSTATUS TEXT);
      CREATE TABLE t_contract (CONTRACTID TEXT, MEMBERID TEXT, LOANID TEXT, BALANCEAMT TEXT, ISSTATUS TEXT);
      CREATE TABLE m_loan (LOANID TEXT, LOANNAME TEXT, LOANTYPE TEXT, ISSTATUS TEXT);
      INSERT INTO t_contract_d VALUES ('c-1', '120.50', '20241231', 1, '2567', 'Y');
      INSERT INTO t_contract_d VALUES ('c-1', '100.25', '20231231', 1, '2566', 'Y');
      INSERT INTO t_contract VALUES ('c-1', 'm-1', 'loan-a', '0', 'Y');
      INSERT INTO m_loan VALUES ('loan-a', 'Mock loan A', 'mock', 'Y');
    """)
    db.close()
    context = AuditContext(DatasetInfo("mock", "Mock", "synthetic-demo", "now", "snapshot", {}, {}, path))
    report = run_opening_balance_report(context, "2567")
    assert report.result.status == "completed_no_exception"
    assert report.rows == ({"loan_id": "loan-a", "loan_name": "Mock loan A", "system_opening_amount": 120.5},)


def test_workpaper_exports_have_formulas_and_a_pdf(tmp_path):
    report = run_workpaper_report(_context(tmp_path), "01042556", "31032557", "2556")
    workbook = load_workbook(BytesIO(build_xlsx(report.rows, "31032557")), data_only=False)
    sheet = workbook.active
    assert sheet.page_setup.orientation == "landscape"
    assert sheet["G9"].value == "=SUM(G8:G8)"
    assert sheet["A1"].value == "กระดาษทำการประกอบ"
    pdf = build_pdf(report.rows, "31032557")
    assert pdf.startswith(b"%PDF")
    assert build_pdf(({"loan_name": "A & B <C>"},), "31032557").startswith(b"%PDF")


def test_contract_closing_uses_tranymd_and_returns_conversion_statuses(tmp_path):
    path = tmp_path / "closing.sqlite"
    db = sqlite3.connect(path)
    db.executescript("""
      CREATE TABLE t_contract (CONTRACTID TEXT, MEMBERID TEXT, LOANID TEXT, ALLOWAMT TEXT, BALANCEAMT TEXT, LOANNET TEXT, ISDEDUCT TEXT, INTDUE TEXT, INTOVERDUE TEXT, FEEDUE TEXT, FEEOVERDUE TEXT, ISSTATUS TEXT);
      CREATE TABLE t_contract_d (CONTRACTID TEXT, MEMBERID TEXT, TRANYMD TEXT, ISSTATUS TEXT, LINEID INTEGER);
      CREATE TABLE t_contract_due (CONTRACTID TEXT, BALANCEDUE TEXT, ISSTATUS TEXT);
      CREATE TABLE t_gua (CONTRACTID TEXT, ISSTATUS TEXT);
      CREATE TABLE m_loan (LOANID TEXT, LOANNAME TEXT, LOANTYPE TEXT);
      CREATE TABLE member (MEMBC TEXT, PRECODE TEXT, MEMBN TEXT, MEMBS TEXT);
      CREATE TABLE Prename (PRECODE TEXT, MEMBP TEXT);
      INSERT INTO m_loan VALUES ('L','Synthetic','standard'); INSERT INTO member VALUES ('M','P','Ada','Test'); INSERT INTO Prename VALUES ('P','Ms.');
      INSERT INTO t_contract VALUES ('old-ok','M','L','0','0','0','N','0','0','0','0','C'), ('new-ok','M','L','100','0','95','Y','0','0','0','0','Y'), ('old-open','M','L','0','5','0','N','0','0','0','0','Y'), ('new-open','M','L','100','0','95','Y','0','0','0','0','Y'), ('old-cross','M','L','0','0','0','N','0','0','0','0','C'), ('new-cross','M','L','100','0','95','Y','0','0','0','0','Y'), ('new-missing','N','L','100','0','95','Y','0','0','0','0','Y');
      INSERT INTO t_contract_d VALUES ('old-ok','M','25670110','Y',1), ('new-ok','M','25670110','Y',1), ('old-open','M','25670112','Y',1), ('new-open','M','25670114','Y',1), ('old-cross','M','25670120','Y',1), ('new-cross','M','25670122','Y',1), ('new-missing','N','25670125','Y',1);
      INSERT INTO t_contract_due VALUES ('old-ok','0','Y'), ('old-open','0','Y'), ('old-cross','0','Y'); INSERT INTO t_gua VALUES ('old-open','Y');
    """)
    db.close()
    context = AuditContext(DatasetInfo("closing", "Closing", "synthetic-demo", "now", "snapshot", {}, {}, path))
    report = run_contract_closing_report(context, "01012024", "31012024", 7)
    statuses = {row["conversion_status"] for row in report.rows}
    assert "ปกติ (ปิด-เปิดวันเดียวกัน)" in statuses
    assert "เฝ้าระวัง: ปิด-เปิดข้ามวัน" in statuses
    assert "ผิดปกติ: สัญญาเก่ายังไม่ปิด/มียอดค้าง" in statuses
    assert "ตรวจสอบเพิ่ม: ไม่พบสัญญาเก่าในช่วงเวลา" in statuses
    assert any(row["has_active_guarantee"] for row in report.rows)
    workbook = load_workbook(BytesIO(build_closing_xlsx(report.rows)), data_only=False)
    assert workbook.sheetnames == ["Summary", "Detail"]
    assert workbook["Summary"]["B7"].value == "=SUM(B3:B6)"
    assert build_closing_pdf(report.rows).startswith(b"%PDF")
