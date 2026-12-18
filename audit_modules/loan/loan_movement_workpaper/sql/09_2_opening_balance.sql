/*
  09.2 เปรียบเทียบยอดยกมา (Microsoft SQL Server)
  Parameter: @PrevYearID has the same type as T_CONTRACT_D.YEARID.
  This read-only query uses only the confirmed fields for this screen.
*/
WITH latest_contract_balance AS (
    SELECT
        d.CONTRACTID,
        d.BALANCEAMT,
        ROW_NUMBER() OVER (
            PARTITION BY d.CONTRACTID
            ORDER BY d.TRANYMD DESC, d.LINEID DESC
        ) AS row_number
    FROM dbo.T_CONTRACT_D AS d
    WHERE d.YEARID <= @PrevYearID
      AND d.ISSTATUS = 'Y'
)
SELECT
    l.LOANID,
    l.LOANNAME,
    SUM(COALESCE(b.BALANCEAMT, 0)) AS SystemOpeningAmount
FROM latest_contract_balance AS b
INNER JOIN dbo.T_CONTRACT AS c
    ON c.CONTRACTID = b.CONTRACTID
INNER JOIN dbo.M_LOAN AS l
    ON l.LOANID = c.LOANID
WHERE b.row_number = 1
GROUP BY l.LOANID, l.LOANNAME
ORDER BY l.LOANNAME, l.LOANID;
