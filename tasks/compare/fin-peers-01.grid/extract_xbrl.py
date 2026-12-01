import json,sys
T=sys.argv[1]
ciks={'dal':'0000027904','ual':'0000100517','aal':'0000006201','luv':'0000092380','alk':'0000766421','jblu':'0001158463','ulcc':'0001670076'}
q3={'dal':'0000027904-26-000038','ual':'0000100517-26-000186','aal':'0000006201-26-000065','luv':'0000092380-26-000107','alk':'0000766421-26-000049','jblu':'0001158463-26-000097','ulcc':'0001670076-26-000103'}
keep=['Payments','Cash','Lease','Securities','Refin','Revenue','OperatingIncomeLoss','NetIncomeLoss','EarningsPerShare','WeightedAverageNumberOf','CashAndCash','CashCash','ShortTermInvestments','AvailableForSaleSecuritiesDebtSecuritiesCurrent','MarketableSecurities','Restricted','LongTermDebt','DebtAndCapitalLease','DebtLongterm','FinanceLeaseLiability','OperatingLeaseLiability','NetCashProvidedByUsedIn','PaymentsToAcquire','PaymentsForRepurchase','StockholdersEquity','IncomeTaxExpenseBenefit','IncomeLossFromContinuingOperationsBeforeIncomeTaxes','OperatingExpenses','CostsAndExpenses','FuelCosts','Assets']
for k,c in ciks.items():
    d=json.load(open(f'dl/facts_{c}.json'))
    out=[f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c}.json','Read 2026-12-01',
         f'{d["entityName"]} - XBRL facts extracted from the SEC companyfacts JSON (raw values, not transcribed).',
         'Format: taxonomy:tag | period (start..end or instant) | value unit | accession | form | filed',
         f'--- Facts reported in the Q3 2026 Form 10-Q, accession {q3[k]} ---']
    extra=[]
    for tax,tags in d['facts'].items():
        for tag,v in sorted(tags.items()):
            for unit,arr in v['units'].items():
                for f in arr:
                    line=f"{tax}:{tag} | {f.get('start','')}..{f['end']} | {f['val']} {unit} | {f['accn']} | {f['form']} | {f['filed']}"
                    if f['accn']==q3[k] and any(p in tag for p in keep) and f['end'] in('2026-09-30','2025-09-30','2025-12-31'):
                        out.append(line)
                    elif tag in('NetCashProvidedByUsedInOperatingActivities','PaymentsToAcquireProductiveAssets','OtherCostAndExpenseOperating') and f['form']=='10-Q' and f['end'] in('2026-06-30','2025-09-30') and f['accn']!=q3[k] and f.get('start','')[5:]=='01-01' or (tag in('PaymentsToAcquireProductiveAssets','OtherCostAndExpenseOperating') and f['form']=='10-Q' and f['end']=='2025-09-30' and f['accn']!=q3[k]):
                        if f['filed']>='2025-10-01': extra.append(line)
    out.append('--- Facts from other 10-Qs used for subtraction / restatement checks (H1 2026 from the Q2 2026 10-Q; periods ending 2025-09-30 as ORIGINALLY reported in the Q3 2025 10-Q) ---')
    out+=sorted(set(extra))
    open(f'{T}/sources/{k}-xbrl-companyfacts.txt','w').write('\n'.join(out)+'\n')
    print(k,len(out),len(extra))
