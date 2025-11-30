import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px

# Configuración de la página
st.set_page_config(page_title="Comparador de Inversión", layout="wide")

st.title("Comparador de Rentabilidad de Cartera vs S&P 500")

# Sidebar
st.sidebar.header("Configuración")
assets_input = st.sidebar.text_input("Mis Activos (separados por comas)", value="TEF.MC, BBVA.MC")
benchmark_input = st.sidebar.text_input("Benchmark", value="^GSPC")

# Procesar tickers
assets = [t.strip() for t in assets_input.split(",") if t.strip()]
benchmark = benchmark_input.strip()

tickers = assets + [benchmark] if benchmark else assets

if tickers:
    try:
        # Descargar datos
        # threads=False para evitar bloqueos
        raw_data = yf.download(tickers, period="2y", threads=False)
        
        if raw_data.empty:
            st.warning("No se encontraron datos para los tickers especificados. Por favor, verifica que sean correctos.")
        else:
            # Intentar obtener Adj Close, si no, usar Close
            if 'Adj Close' in raw_data:
                data = raw_data['Adj Close']
            elif 'Close' in raw_data:
                data = raw_data['Close']
            else:
                st.warning("No se encontraron columnas de precios ('Adj Close' o 'Close') en los datos descargados.")
                data = pd.DataFrame()

            if not data.empty:
                # Eliminar zona horaria para evitar problemas al mezclar mercados
                # Verificamos si tiene zona horaria antes de eliminarla
                if data.index.tz is not None:
                    data.index = data.index.tz_localize(None)
                
                # Alinear fechas y rellenar huecos (festivos)
                # CRÍTICO: ffill() y luego bfill() para asegurar que no hay NaNs al inicio
                data = data.ffill().bfill()
                
                # Normalizar a base 100
                # Usamos el primer índice válido para normalizar
                normalized_data = data / data.iloc[0] * 100
                
                # Renombrar benchmark para la leyenda si existe en los datos
                if benchmark in normalized_data.columns:
                    normalized_data = normalized_data.rename(columns={benchmark: 'Referencia'})

                # Mostrar gráfico
                st.subheader("Evolución de la Rentabilidad (Base 100)")
                
                # Crear figura con Plotly
                fig = px.line(normalized_data, x=normalized_data.index, y=normalized_data.columns, labels={"value": "Valor Base 100", "variable": "Ticker"})
                
                # Estilizar la línea de referencia (Benchmark) para que destaque
                # Usamos 'cyan' como pidió el usuario
                fig.update_traces(selector=dict(name='Referencia'), line=dict(color='cyan', width=4))
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Mostrar datos crudos (opcional)
                with st.expander("Ver datos crudos"):
                    st.dataframe(data)

                # Matriz de Correlación
                st.subheader("Matriz de Correlación")
                corr_matrix = data.pct_change().corr()
                
                # Crear Heatmap: Rojo (+1) a Azul (-1)
                # RdBu_r: Blue (low) -> Red (high). So +1 is Red, -1 is Blue.
                fig_corr = px.imshow(
                    corr_matrix, 
                    text_auto='.2f', 
                    aspect="auto", 
                    color_continuous_scale='RdBu_r',
                    title="Matriz de Correlación"
                )
                st.plotly_chart(fig_corr, use_container_width=True)
                
                # Debug: Mostrar últimos datos para verificar
                st.write("Últimos datos descargados (Debug):")
                st.write(data.tail())
            else:
                 st.warning("Los datos descargados están vacíos después de procesar.")
            
    except Exception as e:
        st.error(f"Ocurrió un error al descargar los datos: {e}")
else:
    st.info("Por favor, ingresa al menos un activo.")
