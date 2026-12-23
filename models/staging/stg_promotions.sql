select product_id, store_id, week as week_number, display_location, mailer_location
from {{ source('raw', 'promotions') }}
