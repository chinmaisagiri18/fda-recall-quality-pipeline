select
    classification,
    classification_level,
    severity_label,
    fda_definition
from {{ ref('recall_classification') }}
