-- Load new S3 files into the raw table. COPY INTO remembers which files it has
-- already loaded (64 days of load metadata), so re-running is safe.

use role transformer;
use warehouse recalls_wh;
use schema recalls.raw;

copy into raw.drug_enforcement
from @openfda_stage
file_format = (format_name = ndjson_ff)
pattern = '.*[.]ndjson'
match_by_column_name = case_insensitive
include_metadata = (_file_name = metadata$filename)
on_error = 'abort_statement';

-- Reconcile: rows loaded per file should equal the row count in that file's manifest.
select _file_name, count(*) as rows_loaded
from raw.drug_enforcement
group by 1
order by 1 desc
limit 10;

-- Schedule the same COPY weekly, two hours after the Lambda runs.
create or replace task load_openfda_weekly
  warehouse = recalls_wh
  schedule = 'USING CRON 0 14 * * FRI UTC'
as
  copy into raw.drug_enforcement
  from @openfda_stage
  file_format = (format_name = ndjson_ff)
  pattern = '.*[.]ndjson'
  match_by_column_name = case_insensitive
  include_metadata = (_file_name = metadata$filename)
  on_error = 'abort_statement';

alter task load_openfda_weekly resume;
