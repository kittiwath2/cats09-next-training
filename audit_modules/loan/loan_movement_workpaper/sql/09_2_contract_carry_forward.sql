/* 09.2 detail query. Parameters: @PrevYearID, @CurrYearID */
WITH PreviousClosing AS (
  SELECT d.CONTRACTID, d.MEMBERID, d.BALANCEAMT, d.INTDUE, d.INTOVERDUE, d.FEEDUE, d.FEEOVERDUE,
    ROW_NUMBER() OVER (PARTITION BY LTRIM(RTRIM(d.CONTRACTID)) ORDER BY d.TRANYMD DESC, d.LINEID DESC) rn
  FROM dbo.T_CONTRACT_D d WHERE d.YEARID <= @PrevYearID AND LTRIM(RTRIM(d.ISSTATUS))='Y'
), CurrentOpening AS (
  SELECT d.CONTRACTID, d.MEMBERID, d.BALANCEAMT, d.INTDUE, d.INTOVERDUE, d.FEEDUE, d.FEEOVERDUE,
    ROW_NUMBER() OVER (PARTITION BY LTRIM(RTRIM(d.CONTRACTID)) ORDER BY d.TRANYMD ASC, d.LINEID ASC) rn
  FROM dbo.T_CONTRACT_D d WHERE d.YEARID = @CurrYearID AND LTRIM(RTRIM(d.ISSTATUS))='Y'
), Matched AS (
  SELECT COALESCE(p.CONTRACTID, c.CONTRACTID) CONTRACTID, COALESCE(p.MEMBERID,c.MEMBERID) MEMBERID,
    p.BALANCEAMT PrevPrincipal, p.INTDUE+p.INTOVERDUE PrevInterest, p.FEEDUE+p.FEEOVERDUE PrevFee,
    c.BALANCEAMT CurrPrincipal, c.INTDUE+c.INTOVERDUE CurrInterest, c.FEEDUE+c.FEEOVERDUE CurrFee
  FROM PreviousClosing p FULL OUTER JOIN CurrentOpening c ON LTRIM(RTRIM(p.CONTRACTID))=LTRIM(RTRIM(c.CONTRACTID))
  WHERE (p.rn=1 OR p.rn IS NULL) AND (c.rn=1 OR c.rn IS NULL)
)
SELECT m.*, l.LOANNAME,
  COALESCE(m.CurrPrincipal,0)-COALESCE(m.PrevPrincipal,0) DiffPrincipal,
  COALESCE(m.CurrInterest,0)-COALESCE(m.PrevInterest,0) DiffInterest,
  COALESCE(m.CurrFee,0)-COALESCE(m.PrevFee,0) DiffFee,
  CASE WHEN m.PrevPrincipal IS NULL THEN N'ผิดพลาด: โผล่ในงวดปัจจุบัน'
       WHEN m.CurrPrincipal IS NULL THEN N'ผิดพลาด: ไม่พบในงวดปัจจุบัน'
       WHEN COALESCE(m.CurrPrincipal,0)=COALESCE(m.PrevPrincipal,0) AND COALESCE(m.CurrInterest,0)=COALESCE(m.PrevInterest,0) AND COALESCE(m.CurrFee,0)=COALESCE(m.PrevFee,0) THEN N'ถูกต้อง'
       ELSE N'ผิดพลาด: ยอดไม่ตรง' END CheckStatus
FROM Matched m LEFT JOIN dbo.T_CONTRACT h ON LTRIM(RTRIM(h.CONTRACTID))=LTRIM(RTRIM(m.CONTRACTID))
LEFT JOIN dbo.M_LOAN l ON LTRIM(RTRIM(l.LOANID))=LTRIM(RTRIM(h.LOANID));

/* Wrap the detail query above as CTE Detail, then use this KPI query. */
-- SELECT COUNT(*) TotalContracts, SUM(CASE WHEN CheckStatus=N'ถูกต้อง' THEN 1 ELSE 0 END) CorrectContracts,
-- SUM(CASE WHEN CheckStatus<>N'ถูกต้อง' THEN 1 ELSE 0 END) ErrorContracts,
-- SUM(DiffPrincipal) NetPrincipalDiff, SUM(DiffInterest) NetInterestDiff, SUM(DiffFee) NetFeeDiff FROM Detail;
