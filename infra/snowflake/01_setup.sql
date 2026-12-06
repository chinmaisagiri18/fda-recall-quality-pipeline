-- One-time Snowflake setup for the FDA recall pipeline.
-- Run as ACCOUNTADMIN in a Snowflake trial account (30 days, $400 credits; this
-- project uses a small fraction). Replace the <...> placeholders first.

use role accountadmin;

-- Compute: smallest warehouse, suspends after 60s idle to save credits.
create warehouse if not exists recalls_wh
  warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true initially_suspended = true;

create database if not exists recalls;
create schema if not exists recalls.raw;
create schema if not exists recalls.analytics;

-- Least-privilege role for dbt and the load task.
create role if not exists transformer;
grant usage on warehouse recalls_wh to role transformer;
grant all on database recalls to role transformer;
grant all on all schemas in database recalls to role transformer;
grant role transformer to user <your_snowflake_user>;

-- S3 access through an IAM role (no keys stored in Snowflake).
create storage integration if not exists s3_recalls_int
  type = external_stage
  storage_provider = 'S3'
  enabled = true
  storage_aws_role_arn = '<SnowflakeReadRoleArn from the SAM stack outputs>'
  storage_allowed_locations = ('s3://<your-bucket>/openfda/');

-- Copy STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID from this output
-- into the SnowflakeReadRole trust policy in AWS (IAM console > Roles > Trust relationships).
desc integration s3_recalls_int;

grant usage on integration s3_recalls_int to role transformer;

use role transformer;
use warehouse recalls_wh;
use schema recalls.raw;

create file format if not exists ndjson_ff type = json strip_outer_array = false;

create stage if not exists openfda_stage
  storage_integration = s3_recalls_int
  url = 's3://<your-bucket>/openfda/drug_enforcement/'
  file_format = ndjson_ff;

-- Raw (bronze) table: append-only, every column a string. Typing happens in dbt.
create table if not exists raw.drug_enforcement (
  recall_number varchar, event_id varchar, status varchar, classification varchar,
  product_type varchar, recalling_firm varchar, address_1 varchar, city varchar,
  state varchar, postal_code varchar, country varchar, product_description varchar,
  product_quantity varchar, code_info varchar, reason_for_recall varchar,
  distribution_pattern varchar, voluntary_mandated varchar, initial_firm_notification varchar,
  recall_initiation_date varchar, center_classification_date varchar, termination_date varchar,
  report_date varchar,
  openfda_brand_name varchar, openfda_generic_name varchar, openfda_manufacturer_name varchar,
  openfda_route varchar, openfda_product_type varchar, openfda_application_number varchar,
  reason_hash varchar, record_hash varchar, _source varchar, _loaded_at varchar,
  _file_name varchar default null
);

-- LLM / keyword root-cause tags land here (written by genai/classify_llm.py).
create table if not exists raw.recall_reason_classifications (
  reason_hash varchar, root_cause_code varchar, confidence float,
  method varchar, model varchar, classified_at varchar
);
