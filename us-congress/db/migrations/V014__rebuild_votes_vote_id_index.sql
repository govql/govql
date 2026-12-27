-- Repair the unique vote_id index used by vote upserts and vote-position foreign keys.
REINDEX INDEX public.votes_vote_id_key;
