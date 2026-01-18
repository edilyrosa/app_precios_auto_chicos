
#* Sistema de Precios Multi-Moneda en Tiempo Real Archivo único - Ejecutar: streamlit run app.py

import os
from dotenv import load_dotenv
from supabase import create_client

import streamlit as st          # ← Crea la página bonita
import requests                 # ← Consumo de APIs REST
from datetime import datetime   # ← Establecer los tiempos de cuando actualizar la app automaticamente.
import pandas as pd             # ← Para crear un dataframe que sera el cuerpo de la tabla
import time                     # ← Para pausar la app, un momento antes de recargarla.


#* ============================================================================
#* CONFIGURACIÓN: ← Prepara conexiones (Supabase, API)
#* ============================================================================
load_dotenv()
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
UPDATE_INTERVAL = 120

@st.cache_resource
#*Creamos al client supa
def get_supabase_client():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

#* traemos la data de la bbdd
def obtener_productos():
    try:
        supabase = get_supabase_client()
        response = supabase.from_('productos').select("*").execute()
        productos =  response.data
        print("\n" + "="*60)
        print("📦 PRODUCTOS DESDE SUPABASE")
        print("="*60)
        print(f"{'ID':<4} {'NOMBRE':<25} {'PRECIO USD':<12}")
        print("-"*60)
        
        for p in productos:
            print(f"{p['id']:<4} {p['nombre'][:24]:<25} ${float(p['precio_usd']):<11.2f}")
        
        print(f"\n✅ Total: {len(productos)} productos")
        print("="*60)
        return productos
    
    except Exception as e:
        print('❌ Error llamar a supabase', e)
obtener_productos()

#* traer las tasas de cambio de la API
def obtener_tasas_cambio():
    try:
        response = requests.get('https://api.exchangerate-api.com/v4/latest/USD', timeout=10)
        data = response.json()
        return {
            'MXN':data['rates']['MXN'],
            'COP':data['rates']['COP']
        }
    except:
        print('An exception occurred')
print(obtener_tasas_cambio())

#* funciones de la data
def actualizar_precio_producto(producto_id, nuevo_precio_usd):
    supabase = get_supabase_client()
    supabase.table('productos').update({'precio_usd':nuevo_precio_usd}).eq('id', producto_id).execute()

def calcular_precios_convertidos(productos, tasas):
    for producto in productos:
        precio_usd = float(producto['precio_usd'])
        producto['precio_mxn'] = round(precio_usd * tasas['MXN'], 2)
        producto['precio_cop'] = round(precio_usd * tasas['COP'], 2)
        producto['tasa_mxn'] = tasas['MXN']
        producto['tasa_cop'] = tasas['COP']
    return productos

print("\n" + "="*60)
print("📦 PRODUCTOS DESDE SUPABASE")
print("="*60)
print(f"{'ID':<4} {'NOMBRE':<25} {'PRECIO USD':<12} {'PRECIO MXN':<12} {'PRECIO COP':<12}") 
print("-"*60)
productos = calcular_precios_convertidos(obtener_productos(), obtener_tasas_cambio())  
#* MOSTRAMOS QUE HAY EN LA VAR PRODUCTOS 
for p in productos:
    print(f"{p['id']:<4} {p['nombre'][:24]:<25} ${float(p['precio_usd']):<11.2f} ${float(p['precio_mxn']):<11.2f} ${float(p['precio_cop']):<11.2f} ")
        
print(f"\n✅ Total: {len(productos)} productos")
print("="*60)
    

#* creando la page web
st.set_page_config(
    page_title='Precios Multimoneda',
    page_icon='💸',
    layout='wide'
)

st.title('💰Sistema de Control de precios multimoneda') #& >h1
st.markdown('-----')                                     #&<hr

#* creando las variables de sesion de estado de la aplicacion
if "tasas_anteriores" not in st.session_state:
    st.session_state.tasas_anteriores = {"MXN":0, "COP":0}
    
if "ultima_actualizacion" not in st.session_state:
    st.session_state.ultima_actualizacion = datetime.now()

#* crear un panel de las tasas
st.subheader('📊 Tasas de Cambio Actuales')             #& <h2
tasas = obtener_tasas_cambio()

#* var BOOL para saber si cambiaron las tasas.
cambio_mxn = tasas['MXN'] != st.session_state.tasas_anteriores['MXN']
cambio_cop = tasas['COP'] != st.session_state.tasas_anteriores['COP']

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "🇲🇽 Peso Mexicano (MXN)",
        f'{tasas['MXN']:.4f}',
        delta = f'{tasas['MXN'] - st.session_state.tasas_anteriores['MXN'] }' if cambio_mxn else None 
    )
    
with col2:
    st.metric(
        "🇨🇴 Peso Colombiano (COP)",
        f'{tasas['COP']:.4f}',
        delta = f'{tasas['COP'] - st.session_state.tasas_anteriores['COP'] }' if cambio_cop else None 
    )
    
with col3:
    st.metric(
        "⏰ Última Actualización",
        f'{tasas['COP']:.4f}',
        st.session_state.ultima_actualizacion.strftime('%H:%M:%S')
    )

#* Actualizaqcion de las variables de sesion
st.session_state.tasas_anteriores = tasas.copy()
st.markdown('----')

# #* tabla de productos con Panda.
# st.subheader('🛍️ Lista de Productos y Precios')

# try:
#     productos = obtener_productos()
    
#     if not productos:
#         st.warning('⚠️ no hay productos en la base de datos')
    
# except Exception as e:
#     print('Ocurrio un errro en la BBDD')


#* ============================================================================
#* TABLA DE PRODUCTOS CON PANDAS
#* ============================================================================
st.subheader("🛍️ Lista de Productos y Precios") #& UI: <h2 de la pag web

try:
    #* Obtener productos
    productos = obtener_productos()
    
    if not productos:
        st.warning("⚠️ No hay productos en la base de datos") #& UI
    else: #* Ahora que tenemos los productos. 
        productos = calcular_precios_convertidos(productos, tasas)
        #* 🔥 Calcular precios convertidos, tendriamos la tabla con las 4 columnas *: precios y tasas
        
        #* Crear una LISTA, con la crearemos el DataFrame de Pandas.
        datos_tabla = []
        for p in productos:
            datos_tabla.append({
                'ID': p['id'],
                'Producto': p['nombre'],
                'Precio USD': f"${p['precio_usd']:,.2f}",
                'Precio MXN': f"${p['precio_mxn']:,.2f}",
                'Tasa USD→MXN': f"{p['tasa_mxn']:.4f}",
                'Precio COP': f"Bs. {p['precio_cop']:,.2f}",
                'Tasa USD→COP': f"{p['tasa_cop']:.4f}"
            })
        df = pd.DataFrame(datos_tabla) #& UI: <table 
        
        #& UI: Mostrar tabla con estilo
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "ID": st.column_config.NumberColumn("ID", width="small"),
                "Producto": st.column_config.TextColumn("Producto", width="large"),
                "Precio USD": st.column_config.TextColumn("💵 Precio USD", width="medium"),
                "Precio MXN": st.column_config.TextColumn("🇲🇽 Precio MXN", width="medium"),
                "Tasa USD→MXN": st.column_config.TextColumn("Tasa USD→MXN", width="small"),
                "Precio COP": st.column_config.TextColumn("🇻🇪 Precio COP", width="medium"),
                "Tasa USD→COP": st.column_config.TextColumn("Tasa USD→COP", width="small"),
            }
        )
        
except Exception as e:
    st.error(f"❌ Error al cargar productos: {e}")
    st.info("Verifica tu conexión a Supabase y que las credenciales estén en .env")

st.markdown("---") #& UI: <hr

#* ============================================================================
#* FORMULARIO DE ACTUALIZACIÓN DE PRECIO: SELECT + FORMULARIO
#* ============================================================================
st.subheader("✏️ Actualizar Precio de Producto") #& UI: <h2 de la pag web

col_form1, col_form2 = st.columns([1, 2])         #& UI: 2 columnas 33% y 67%

with col_form1:  #* 🔥SELECT! de producto para: Precio y modifica con el form
   
    if productos:
        opciones = {f"{p['id']} - {p['nombre']}": p['id'] for p in productos} #* Creando un Dict → {"id-nombre":id} por producto
        
        producto_seleccionado = st.selectbox( #& UI: <SELECT + options, 🔥atrapa la opcion seleccionada
            "Selecciona un producto:",
            options=list(opciones.keys()) #& UI: <options el seleccioando para mostrar precio y ser actualizado
        )
        producto_id = opciones[producto_seleccionado] #* 🔥Lo necesitaremos para saber el precio y actualizar el registro
        
        #* Mostrar precio actual
        producto_actual = next(p for p in productos if p['id'] == producto_id)
        #* next() buscador inteligente, que devuelve el elemento que cumple una condición.
        
        st.info(f"💵 Precio actual: **${producto_actual['precio_usd']:.2f} USD**") #& UI: <div de precio

with col_form2: #* Formulario de actualización
   
    with st.form("form_actualizar_precio"): #& UI: <Form, text id parametro.
        nuevo_precio = st.number_input(     #& UI: <input numerico
            "Nuevo precio en USD:",         #& UI: <label o texto
            min_value=0.01,
            value=float(producto_actual['precio_usd']), #& UI: value
            step=0.01,
            format="%.2f"
        )
        
        col_btn1, col_btn2 = st.columns(2) #& UI: 1 columna con 2 botones
        
        with col_btn1:
            submit_button = st.form_submit_button("💾 Actualizar Precio", use_container_width=True)
        with col_btn2:
            if st.form_submit_button("🔄 Recargar Datos", use_container_width=True):
                st.rerun() #!RESETEEEEEE!!
        
        if submit_button: #* Click sobre "💾 Actualizar Precio"
            try:
                actualizar_precio_producto(producto_id, nuevo_precio)
                st.success(f"✅ Precio actualizado correctamente a ${nuevo_precio:.2f} USD") #& UI: <div
                time.sleep(1) # Esperas un momento antes de recargar.
                st.rerun()    # vuelve a ejecutar todo el script desde el inicio: leer las tasas, traer los productos de Supabase,
                # LA TABLA! y los valores mostrados SE ACTUALICEN con el nuevo precio.
            except Exception as e:
                st.error(f"❌ Error al actualizar: {e}")

#* ============================================================================
#* AUTO-REFRESH PARA DETECTAR CAMBIOS EN TASAS
#* ============================================================================
st.markdown("---")
col_auto1, col_auto2 = st.columns([3, 1]) #& UI: 2 columnas 75% y 25%

with col_auto1:  #& UI: <div de 75%
    st.info("🔄 La aplicación se actualiza automáticamente cada 2 minutos para detectar cambios en las tasas de cambio")

with col_auto2: #& UI: <div de 25%, dentro un boton
    if st.button("🔄 Actualizar Ahora", use_container_width=True):
        st.session_state.ultima_actualizacion = datetime.now() #refrescamos el tiempo, de la ultima altualizacion
        st.rerun() # Refresca tasas, productos, métricas, tabla, etc.

#* Timer de actualización
#*  Cuántos segundos han pasado desde la última actualización.
tiempo_transcurrido = (datetime.now() - st.session_state.ultima_actualizacion).seconds 

if tiempo_transcurrido >= UPDATE_INTERVAL:    #* Ya pasaron los 120 segundos, entra en este bloque.
    st.session_state.ultima_actualizacion = datetime.now() #* Actualizar y guarda esta hora como referencia para la próxima.
    st.rerun()
else:                                         #! todavía no llegamos a los 120 segundos?
    tiempo_restante = UPDATE_INTERVAL - tiempo_transcurrido
    minutos = tiempo_restante // 60 #* Convierte a minutos: Divide los sg restantes entre 60 y se queda con la parte entera.
    segundos = tiempo_restante % 60 #* MODULO: Calcula el resto de dividir por 60, o sea los segundos sobrantes.
    st.caption(f"⏳ Próxima actualización en {minutos}:{segundos:02d} minutos")
    time.sleep(20) #* Espera 20 segundos antes de volver a evaluar, entonces este else ocurrira cada 20s
    st.rerun()
    
#&FINNN! 🤸🏻‍♂️🥳