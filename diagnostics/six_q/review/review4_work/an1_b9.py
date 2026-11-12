import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an1_s1 as a
for t in sys.argv[1:]:
    sub, cf = a.load(a.T2C[t]); g = cf["facts"]["us-gaap"]
    print("==", t)
    for c in ["LongTermDebt", "LongTermDebtNoncurrent", "LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebtAndCapitalLeaseObligationsCurrent", "LongTermNotesPayable", "SeniorLongTermNotes", "NotesPayableCurrent", "ShortTermBorrowings", "CommercialPaper", "DebtInstrumentCarryingAmount", "ConvertibleNotesPayable", "SeniorNotes", "DebtLongtermAndShorttermCombinedAmount", "LongTermLineOfCredit", "SecuredDebt"]:
        s = a.inst_series(g, c)
        if s:
            ks = sorted(s)[-7:]
            print("  ", c, [(k, round(s[k]["val"] / 1e6)) for k in ks])
    for c in a.REV:
        s = a.dur_series(g, c, 80, 100)
        if s: print("  REVQ", c, sorted((k[1], round(v["val"] / 1e6)) for k, v in s.items())[-3:], "n", len(s))
