INSERT INTO "raw"."transactions"("source_row_id", "value", "_dlt_load_id", "_dlt_id") SELECT "source_row_id", "value", "_dlt_load_id", "_dlt_id" FROM "raw_staging"."transactions" WHERE 1 = 1
