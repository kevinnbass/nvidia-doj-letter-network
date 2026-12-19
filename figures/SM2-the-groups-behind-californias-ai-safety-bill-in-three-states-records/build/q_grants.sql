select g.object_id, g.ein as filer_ein, coalesce((select i.taxpayer_name from lake.irs_990_index i where i.object_id=g.object_id limit 1),'') as filer_name, g.tax_year, g.schedule, g.recipient_name, g.grant_amount, left(g.grant_purpose,200) as purpose
from lake.irs_990_grants_canonical g
where g.recipient_name ~* '(encode|secure ai project|economic security (project action|california|ca action))'
   or (g.recipient_name ~* 'march on' and g.grant_purpose ~* 'encode')
order by g.recipient_name, g.tax_year, g.grant_amount desc;
