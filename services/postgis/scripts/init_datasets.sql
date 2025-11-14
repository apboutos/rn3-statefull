CREATE DATABASE datasets;
\c datasets;
CREATE EXTENSION postgis;
CREATE EXTENSION postgis_topology;
CREATE EXTENSION fuzzystrmatch;
CREATE EXTENSION postgis_tiger_geocoder;

create or replace function public.is_valid_json(value text)
 returns boolean
as
$$
begin
 return (value::json is not null);
exception
 when others then
 return false;
end;
$$
language plpgsql
immutable;

CREATE OR REPLACE FUNCTION public.insert_geometry_function()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$ begin NEW.geometry := public.ST_GeomFromText(public.ST_AsText(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON(NEW.value::json->'geometry'),
((NEW.value::json->'properties')::json->>'srid')::integer),
4326)),4326);
return new;
exception
when others then
NEW.geometry := null;
if new.value <> '' then
    new.geometry_error := sqlstate || ' ' || sqlerrm;
end if;
return new;
end;
$function$
;

CREATE TYPE public.geom_update AS (
    id text,
    value text);

-- DROP FUNCTION public.insert_geometry_function_notrigger(int8, _geom_update);
CREATE OR REPLACE FUNCTION public.insert_geometry_function_notrigger(datasetid bigint, arr geom_update[])
RETURNS text
LANGUAGE plpgsql
AS $function$
        declare
        geomErr text;
        geom public.geometry;
        idKey text;
        valueKey text;
        query text;
        queryerror text;
        begin      
                FOREACH idKey,valueKey in array arr
                   loop
                       begin                           
                      RAISE NOTICE 'another_func(%,%)', idKey,valueKey;
                      geom := public.ST_GeomFromText(public.ST_AsText(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON(valueKey::json->'geometry'),((valueKey::json->'properties')::json->>'srid')::integer),4326)),4326);
                      RAISE NOTICE 'Geom (%)', geom::text;
                      query := 'update dataset_'|| datasetId ||'.field_value fv set geometry = '''|| geom::text ||''' , geometry_error = null where fv.id = '''||idKey||'''';
                      RAISE NOTICE 'Query: %', query;
                      execute query;
                      exception when others then
                        geom := null;
                        RAISE NOTICE 'Geom Err';
                      if valueKey <> '' then
                        geomErr := sqlstate || ' ' || sqlerrm;
                        RAISE NOTICE 'Geom Err: % in dataset %', geomErr,datasetId;
                        queryerror := 'update dataset_'|| datasetId ||'.field_value fv set geometry = null , geometry_error = '''|| geomErr ||''' where fv.id = '''||idKey||'''';
                        RAISE NOTICE 'Query Err: %', query;
                            execute queryerror;
                    end if;
                end;
                   END LOOP;
               return 'Finish';
        end;
$function$
;