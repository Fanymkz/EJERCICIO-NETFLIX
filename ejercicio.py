# Importa las librerías necesarias
import pymysql
import sqlalchemy as sqla
import pandas as pd
import re
import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore


# motor+driver://usuarioBD:clave@ipHostDBMS:puerto/esquema
# pool_recycle controla el tiempo máximo de vida de una conexión en el pool (3600 segundos = 1 hora)
db = sqla.create_engine('mysql+pymysql://mnaTC4029User:mnaTC4029Pass!@20.51.200.131:3306/Netflix', pool_recycle=3600)
conn = db.connect()


#1.- Extrae la información de las películas que duran más de 5 horas.

query = sqla.text("""
  SELECT id,
         title,
         original_title,
         runtime,
         release_date
  FROM movie
  WHERE runtime > 300
""")

df = pd.read_sql(query, conn)
pd.set_option('display.max_columns', None)  # show all columns
pd.set_option('display.width', 1000)        # widen console output
print("RESULTADO DE EJERCICIO - 1. Extrae la información de las películas que duran más de 5 horas:")
print(df)

#2.-  ¿Cuál es el porcentaje de películas disponibles únicamente en EU


query = sqla.text("""
  SELECT 
      ROUND(
          (SUM(CASE WHEN available_globally = 0 THEN 1 ELSE 0 END) * 100.0) / COUNT(*),
          2
      ) AS porciento_EU
  FROM movie
  WHERE available_globally IS NOT NULL
""")


df = pd.read_sql(query, conn)
print("RESULTADO DE EJERCICIO - 2. ¿Cuál es el porcentaje de películas disponibles únicamente en EU en relación con el total, excluyendo los valores `NULL`?:")
print(df)

#3.  ¿Cuáles son los idiomas o regiones originales en la tabla de películas?
#     * ¿Cuántas películas tienen el campo `locale` con valor `NULL`?

query = sqla.text("""
  SELECT DISTINCT locale
  FROM movie
  WHERE locale IS NOT NULL
""")
df = pd.read_sql(query, conn)

query = sqla.text("""
  SELECT COUNT(*) AS cuenta_nulo_locale
  FROM movie
  WHERE locale IS NULL
""")
df2 = pd.read_sql(query, conn)

print("RESULTADO DE EJERCICIO - 3.  ¿Cuáles son los idiomas o regiones originales en la tabla de películas? * ¿Cuántas películas tienen el campo `locale` con valor `NULL`?")
print(df)
print (df2)

#4.  Asumiendo que los valores `NULL` en `locale` corresponden a otro idioma (diferente del inglés), el título original de la película NO debería coincidir con el título principal en dichos registros.
#* Determina cuántas películas tienen títulos diferentes en estos dos campos (`title` y `original_title`).
#*  ¿Coinciden los resultados (cantidad de `NULL` y títulos diferentes)? Si no es así, identifica qué características tienen los registros restantes.
#* Finalmente, concluye si la suposición de que los valores `NULL` en `locale` indican que la película está en otro idioma es válida.


print("RESULTADO DE EJERCICIO - 4.")
# Total de NULL en locale
query = sqla.text("""
    SELECT COUNT(*) AS null_locale_count
    FROM movie
    WHERE locale IS NULL
""")
df_null = pd.read_sql(query, conn)
print("Numero de peliculas con locale NULL:", df_null['null_locale_count'][0])

# NULL en locale y títulos diferentes
query = sqla.text("""
    SELECT COUNT(*) AS diff_titles_count
    FROM movie
    WHERE locale IS NULL
      AND title <> original_title
""")
df_diff = pd.read_sql(query, conn)
print("Numero de peliculas con locale NULL y títulos diferentes:", df_diff['diff_titles_count'][0])

# Identificar registros restantes si no coinciden
query = sqla.text("""
    SELECT id, title, original_title, release_date, runtime
    FROM movie
    WHERE locale IS NULL
      AND title = original_title
""")
df_remaining = pd.read_sql(query, conn)
print("\nRegistros con locale NULL pero título es igual al original:")
print(df_remaining)


#5. Determina el título de la película que ha permanecido más tiempo en el top 10.

query = sqla.text("""
    SELECT m.id, m.title, SUM(v.cumulative_weeks_in_top10) AS semanas
    FROM movie m
    JOIN view_summary v ON m.id = v.movie_id
    GROUP BY m.id, m.title
    ORDER BY semanas DESC
    LIMIT 1
""")
df = pd.read_sql(query, conn)
print("RESULTADO DE EJERCICIO - 5. Determina el título de la película que ha permanecido más tiempo en el top 10:")
print(df)

#6. Identifica los 10 programas de TV con mayor cantidad de temporadas.


query = sqla.text("""
    SELECT t.id, t.title, COUNT(s.id) AS num_seasons
    FROM tv_show t
    JOIN season s ON t.id = s.tv_show_id
    GROUP BY t.id, t.title
    ORDER BY num_seasons DESC
    LIMIT 10
""")
df = pd.read_sql(query, conn)
print("RESULTADO DE EJERCICIO - 6. Identifica los 10 programas de TV con mayor cantidad de temporadas:")
print(df)

#7. ¿Cuáles son los intervalos de fechas de los resúmenes en la tabla `view_summary` de los períodos (`duration`) semestrales?

query = sqla.text("""
    SELECT start_date, end_date
    FROM view_summary
    WHERE duration = 'SEMI_ANNUALLY'
    ORDER BY start_date
""")
df = pd.read_sql(query, conn)
print("RESULTADO DE EJERCICIO - 7. ¿Cuáles son los intervalos de fechas de los resúmenes en la tabla `view_summary` de los períodos (`duration`) semestrales?:")
print(df)

#8 Ordena las temporadas de Grey's Anatomy según la cantidad de vistas registradas en el primer período semestral de 2024.
#  • ¿Cómo interpretarías los resultados obtenidos?

query = sqla.text("""
    SELECT s.season_number, s.title AS titulo_temporada, v.views
    FROM tv_show t
    JOIN season s ON t.id = s.tv_show_id
    JOIN view_summary v ON s.id = v.season_id
    WHERE t.title = "Grey's Anatomy"
      AND v.duration = 'SEMI_ANNUALLY'
      AND v.start_date = '2024-01-01'
    ORDER BY v.views DESC
""")
df = pd.read_sql(query, conn)
print("RESULTADO DE EJERCICIO - 8. Ordena las temporadas de Grey's Anatomy según la cantidad de vistas registradas en el primer período semestral de 2024. • ¿Cómo interpretarías los resultados obtenidos?:")
print(df.to_string(index=False))


#9 Todas las consultas anteriores podrían hacerse también con la lógica relacional implementada en Pandas, que permite replicar la mayoría de las operaciones de SQL. Si los dataframes se han llenado como sigue, resuelve la consulta 8 utilizando las funciones de Pandas.

df_tv_show = pd.read_sql("SELECT * FROM tv_show", conn)
df_season = pd.read_sql("SELECT * FROM season", conn)
df_view_summary = pd.read_sql("SELECT * FROM view_summary", conn)

pattern = re.escape("Grey's Anatomy")  # Escapa el apóstrofe
greys_show = df_tv_show[df_tv_show['title'].str.contains(pattern, case=False, na=False)]

greys_seasons = df_season[df_season['tv_show_id'].isin(greys_show['id'])]

df_view_summary['start_date'] = pd.to_datetime(df_view_summary['start_date'])

vs_2024_sem1 = df_view_summary[
    (df_view_summary['duration'] == 'SEMI_ANNUALLY') &
    (df_view_summary['start_date'] >= '2024-01-01') &
    (df_view_summary['start_date'] <= '2024-06-30')
]

greys_views = pd.merge(
    greys_seasons,
    vs_2024_sem1,
    left_on='id',
    right_on='season_id'
)

greys_views_sorted = greys_views[['season_number', 'title', 'views']].sort_values(
    by='views', ascending=False
).rename(columns={'title': 'season_title'})


print("RESULTADO DE EJERCICIO 9 - Todas las consultas anteriores podrían hacerse también con la lógica relacional implementada en Pandas, que permite replicar la mayoría de las operaciones de SQL. Si los dataframes se han llenado como sigue, resuelve la consulta 8 utilizando las funciones de Pandas:")
print(greys_views_sorted)

#10 Investiga cómo leer la colección `EMPLOYEE` y mostrar su contenido en un dataframe. Asegúrate de incluir el `id` en el resultado

cred = credentials.Certificate('consultancy.json')
firebase_admin.initialize_app(cred)
db = firestore.client()

employees_ref = db.collection('EMPLOYEE')
docs = employees_ref.stream()

employee_list = []
for doc in docs:
    data = doc.to_dict()
    data['id'] = doc.id 
    employee_list.append(data)

df_employees = pd.DataFrame(employee_list)

print("RESULTADO DE EJERCICIO 10 -  Investiga cómo leer la colección `EMPLOYEE` y mostrar su contenido en un dataframe. Asegúrate de incluir el `id` en el resultado:")
print(df_employees)
