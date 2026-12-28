-- Repair the unique bill_id index used by embedding generation and foreign keys.
REINDEX INDEX public.bills_bill_id_key;
