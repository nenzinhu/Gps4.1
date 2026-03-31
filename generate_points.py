import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

# Configurações
SHAPEFILE_PATH = 'Rodovias_SC_04.24/Rodovias_SC.shp'
STEP_METERS = 250
OUTPUT_CSV = 'rodovias_sc_pontos_250m.csv'

def generate_points():
    print(f"Lendo shapefile: {SHAPEFILE_PATH}...")
    gdf = gpd.read_file(SHAPEFILE_PATH)
    
    # Garantir que estamos em metros (EPSG:31982 já é UTM em metros)
    if gdf.crs.to_epsg() != 31982:
        print(f"Reprojetando para SIRGAS 2000 / UTM zone 22S (EPSG:31982)...")
        gdf = gdf.to_crs(epsg=31982)

    # Preparar para conversão para WGS84 (Lat/Long) no final
    gdf_wgs84 = gdf.to_crs(epsg=4326)

    all_points = []

    for idx, row in gdf.iterrows():
        rodovia = row['RODOVIA']
        km_inicial = float(row['KM INICIAL'])
        km_final = float(row['KM FINAL'])
        geom = row['geometry']
        
        if geom is None:
            continue
            
        line_length = geom.length
        # Número de pontos a gerar (extensão / step)
        num_points = int(line_length / STEP_METERS) + 1
        
        # Obter geometria em WGS84 para extrair lat/long
        geom_wgs84 = gdf_wgs84.loc[idx, 'geometry']

        for i in range(num_points):
            distance = i * STEP_METERS
            # Ponto interpolado na geometria UTM
            point_utm = geom.interpolate(distance)
            
            # Ponto interpolado na geometria WGS84 para coordenadas geográficas
            point_wgs84 = geom_wgs84.interpolate(geom_wgs84.project(Point(point_utm.x, point_utm.y), normalized=True), normalized=True)
            # Nota: O método acima de projetar/interpolar em WGS84 pode ter distorções. 
            # Melhor: criar o ponto UTM e transformar para WGS84.
            
            # Cálculo do KM aproximado
            # Se a linha no shapefile não bater exatamente com a extensão KM, fazemos uma regra de três
            # Mas o mais comum é somar a distância percorrida ao KM inicial
            # Converter metros para KM (/1000)
            km_atual = km_inicial + (distance / 1000.0)
            
            # Limitar ao KM Final do trecho (evitar extrapolação por erros de precisão)
            if km_atual > km_final:
                km_atual = km_final

            all_points.append({
                'RODOVIA': rodovia,
                'KM': round(km_atual, 3),
                'UTM_X': point_utm.x,
                'UTM_Y': point_utm.y
            })

    # Criar DataFrame com os resultados UTM
    df_results = pd.DataFrame(all_points)
    
    # Converter as coordenadas UTM para Lat/Long usando Geopandas de forma eficiente
    gdf_final = gpd.GeoDataFrame(
        df_results, 
        geometry=gpd.points_from_xy(df_results.UTM_X, df_results.UTM_Y),
        crs="EPSG:31982"
    ).to_crs(epsg=4326)

    # Adicionar Lat/Long ao CSV final
    df_results['LATITUDE'] = gdf_final.geometry.y
    df_results['LONGITUDE'] = gdf_final.geometry.x
    
    # Remover colunas UTM para o CSV final ficar limpo
    df_results = df_results.drop(columns=['UTM_X', 'UTM_Y'])

    print(f"Salvando {len(df_results)} pontos em {OUTPUT_CSV}...")
    df_results.to_csv(OUTPUT_CSV, index=False, sep=';', decimal=',')
    print("Concluído com sucesso!")

if __name__ == "__main__":
    generate_points()
