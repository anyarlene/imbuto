-- Eurostat household electricity prices — keep payload; expose extract metadata.
-- JSON-stat value maps are unpacked in intermediate/marts.

select
    dataset_code,
    geo,
    relative_path,
    gcs_uri,
    written_at_utc,
    loaded_at,
    payload,
    json_value(payload, '$.label') as dataset_label,
    json_value(payload, '$.updated') as source_updated,
    json_value(payload, '$.source') as source_name
from {{ source('raw', 'eurostat_nrg_pc_204') }}
