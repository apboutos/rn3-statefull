INSERT INTO public.data_provider_group(id, "name", "type")VALUES(1, 'All countries: EEA member countries PLUS other countries and territories', 'COUNTRY');

INSERT INTO public.data_provider(id, "label", code, group_id)VALUES(2, 'Austria', 'AT', 1);
INSERT INTO public.data_provider(id, "label", code, group_id)VALUES(7, 'Bulgaria', 'BG', 1);