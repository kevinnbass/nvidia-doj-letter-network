-- Secure AI Project's Form 990-EZ for tax year 2024 as copied in the IRS's bulk e-file data (TEOS), and the e-file index row naming the return
select ein, business_name, return_type, tax_year, tax_period_end, total_revenue, _source_url from lake.irs_990_teos where ein = '332394289' and tax_year = '2024' group by 1,2,3,4,5,6,7;
select ein, taxpayer_name, return_type, tax_period, object_id, _source_url from lake.irs_990_index where ein = '332394289' group by 1,2,3,4,5,6;
