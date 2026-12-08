# Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

# -- =====================================================================
# -- FWA-G-D08 | schema card ga.fwa_g_schema_card (§6.1) - PYTHON cell (dynamic over all fwa_g_* columns)
# -- Paste the block below into a %python cell.
# -- =====================================================================


# FWA-G-D08 | schema card: one row per column of every fwa_g_* table
# sources : all abhi_bi_platform_prod.ga.fwa_g_* tables
# reuses  : new
# run     : <date time>
from pyspark.sql import functions as F, types as T
import json


CAT = "abhi_bi_platform_prod.ga"
tables = [r.tableName for r in spark.sql(f"SHOW TABLES IN {CAT} LIKE 'fwa_g_*'").collect()
          if r.tableName != "fwa_g_schema_card"]


# never profile values of these (rule 6): ids, codes of people, names, DOB, address
NO_TOP = ("id", "src", "dst", "claim_no", "source_claim_id", "member_code", "policy_number", "policy_id",
          "agent_code", "advisor_code", "current_rm_code", "code", "seller_code", "name", "hospital_name",
          "branch_name", "zonal_manager", "regional_manager", "area_manager", "branch_manager",
          "current_rm_name", "agent_name", "diagnosis", "birth_date", "patient_dob")
AMOUNT_HINT = ("amount", "amt", "premium", "sum_insured")


# available_at tags (rule 9); anything not listed = ASK
TAG = {
  "intimation": ["intimation_date","doa","expected_doa","expected_dod","claim_category","treatment_type",
                 "network_status_raw","icd_level1","icd_level2","icd_block","icd_category","diagnosis",
                 "estimate_amount_raw","claim_sum_insured_raw","hospital_code","rohini_claimtab_raw",
                 "admission_type","benefit_name","dm_claim_category","hospital_caution_status","rohini_id",
                 "hospital_pin_code","insured_city","insured_state","room_catgeory_opted",
                 "expected_date_of_admission","pcs_code","pcs_description","patient_age_recorded",
                 "age_at_intimation_from_dob","age_candidate","age_source"],
  "final_bill": ["dod","date_of_discharge","claim_amount_raw","total_claimed_amount","claimed_amount_nonpositive"],
  "outcome":    ["y"],
  "issuance":   ["term_start","term_end","issue_date","product_code","product_name","product_category","plan_code",
                 "plan_name","policy_variant","business_type","sum_insured","gross_premium","net_premium",
                 "number_of_members","policy_term","policy_num_renewal_years","family_type","pricing_zone",
                 "stp_nstp","uw_stp_nstp_n","new_channel","sub_channel","gender","dm_gender","dm_relationship",
                 "relationship_with_proposer","is_proposer","is_payer","customer_city","customer_state",
                 "individual_family_floater","intermediary_category","bmi_first","policy_city","policy_state"],
  "key":        ["id","src","dst","claim_no","source_claim_id","member_code","policy_number","policy_id",
                 "matched_policy_id","matched_term_start","matched_term_end","claim_term_start","claim_term_end",
                 "agent_code","advisor_code","branch_code","zonal_manager_code","regional_manager_code",
                 "area_manager_code","bm_code","current_rm_code","code","seller_code","event_date","edge_type"],
  "audit":      ["claim_agent_code","term_match_status","claim_source_rows_in_scope","dm_matched",
                 "end_date_variants_for_same_start","distinct_member_cities","gender_values","rohini_values",
                 "channel_values","name_values","city_values","addr_rows","bmi_values","bmi_versions",
                 "selected_label_source","label_resolution_status","valid_sources_disagree","is_labelled",
                 "member_dob_status","age_disagreement_gt_1","updated_at","meta_is_current","bmi_first_ts",
                 "source_table","n_claims","n_policy_terms","first_seen_date","last_seen_date","first_claim_date"],
}
TAG_OF = {c: t for t, cols in TAG.items() for c in cols}
# label table: y is the target; health side tables: values usable only for versions before term start
SPECIAL = {("fwa_g_member_health_versions","pre_existing_disease"): "issuance (versions before term start only)",
           ("fwa_g_member_health_versions","chronic_disease_type"): "issuance (versions before term start only)",
           ("fwa_g_member_bmi","bmi_current"): "audit (current value; use bmi_first)"}


rows = []
for t in tables:
    df = spark.table(f"{CAT}.{t}")
    n = df.count()
    for f in df.schema.fields:
        c, dt = f.name, f.dataType
        col = F.col(f"`{c}`")
        is_num  = isinstance(dt, (T.IntegerType, T.LongType, T.DoubleType, T.FloatType, T.DecimalType, T.ShortType))
        is_date = isinstance(dt, (T.DateType, T.TimestampType))
        filled = col.isNotNull() & (F.trim(col.cast("string")) != "")
        aggs = [F.sum(F.when(filled, 1).otherwise(0)).alias("filled"),
                F.approx_count_distinct(col).alias("n_distinct")]
        if is_num or is_date:
            aggs += [F.min(col).cast("string").alias("mn"), F.max(col).cast("string").alias("mx")]
        if is_num:
            aggs += [F.expr(f"percentile_approx(`{c}`, array(0.01, 0.5, 0.99))").alias("pct")]
            if any(h in c.lower() for h in AMOUNT_HINT):
                aggs += [F.sum(F.when(col <= 0, 1).otherwise(0)).alias("nonpos")]
        r = df.agg(*aggs).collect()[0].asDict()
        top = None
        if r["n_distinct"] is not None and r["n_distinct"] <= 50 and c not in NO_TOP and not is_num and not is_date:
            top = json.dumps({str(x[c]): x["count"] for x in df.groupBy(col.alias(c)).count().orderBy(F.desc("count")).collect()})
        pct = r.get("pct") or [None, None, None]
        rows.append((t, c, dt.simpleString(),
                     SPECIAL.get((t, c), TAG_OF.get(c, "ASK")),
                     round(100.0 * r["filled"] / n, 2) if n else None,
                     int(r["n_distinct"]) if r["n_distinct"] is not None else None,
                     r.get("mn"), r.get("mx"),
                     None if pct[0] is None else float(pct[0]),
                     None if pct[1] is None else float(pct[1]),
                     None if pct[2] is None else float(pct[2]),
                     top,
                     round(100.0 * r["nonpos"] / n, 2) if "nonpos" in r and n else None,
                     f"{CAT}.{t}", None))


schema = ("table_name string, column_name string, data_type string, available_at string, fill_pct double, "
          "n_distinct long, min_value string, max_value string, p01 double, p50 double, p99 double, "
          "top_values string, zero_or_negative_pct double, source string, notes string")
spark.createDataFrame(rows, schema).write.mode("overwrite").format("delta") \
     .saveAsTable(f"{CAT}.fwa_g_schema_card")
print(len(tables), "tables,", len(rows), "columns profiled")
