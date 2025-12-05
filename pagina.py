from flask import Flask, render_template, request, redirect, url_for
import requests
from datetime import datetime
import json
import os
import time

app = Flask(__name__)

# Archivo donde se guardan los datos
ARCHIVO_DATOS = 'portafolios.json'

# CLASES (POO)
# ============================================
class Cripto:
    """clase que representa una criptomoneda en el portafolio"""
    
    def __init__(self, nombre, cantidad, precio_compra):
        self.nombre = nombre.lower()
        self.cantidad = cantidad
        self.precio_compra = precio_compra
        self.precio_actual = 0
        
    
    def calcular_ganancia(self):
        """metodo para calcular ganancia/perdida"""
        ganancia = (self.precio_actual - self.precio_compra) * self.cantidad
        porcentaje = 0
        if self.precio_compra > 0:
            porcentaje = ((self.precio_actual - self.precio_compra) / self.precio_compra) * 100
        
        return {
            'valor': ganancia,
            'porcentaje': porcentaje
        }
    
    def to_dict(self):
        """convertir objeto a diccionario para usar en templates"""
        return {
            'nombre': self.nombre,
            'cantidad': self.cantidad,
            'precio_compra': self.precio_compra,
            'precio_actual': self.precio_actual,
            'ganancia': self.calcular_ganancia()
        }


class Portafolio:
    """clase que representa un portafolio de criptomonedas"""
    
    def __init__(self, nombre):
        self.nombre = nombre
        self.fecha_creacion = datetime.now().strftime('%Y-%m-%d %H:%M')
        self.criptos = [] 
    
    def agregar_cripto(self, nombre, cantidad, precio_compra):
        """metodo para agregar una criptomoneda al portafolio"""
        nueva_cripto = Cripto(nombre, cantidad, precio_compra)
        self.criptos.append(nueva_cripto)
    
    def eliminar_cripto(self, index):
        """metodo para eliminar una criptomoneda del portafolio"""
        if 0 <= index < len(self.criptos):
            self.criptos.pop(index)
    
    def actualizar_precios(self):
        """metodo para actualizar precios de todas las criptos"""
        if not self.criptos:
            return

        
        ids = list(set([cripto.nombre for cripto in self.criptos]))
        ids_string = ','.join(ids)
        
        try:
            # mandamos solo una peticion para todas las criptos 
            url = f'https://api.coingecko.com/api/v3/simple/price?ids={ids_string}&vs_currencies=usd'
            print(f"consultando API: {url}")
            
            response = requests.get(url, timeout=10)
            
            # verificamos el rate limiting 
            if response.status_code == 429:
                print("rate limit alcanzado - espera un momento antes de actualizar")
                return 
            
            # verificamos otros errores 
            if response.status_code != 200:
                print(f"error HTTP {response.status_code}")
                return        
            
            data = response.json()
            print(f" datos recibidos: {data}")
            
            #actualizar cada cripto con el precio que corresponde 
            for cripto in self.criptos:
                if cripto.nombre in data and 'usd' in data[cripto.nombre]:
                    cripto.precio_actual = data[cripto.nombre]['usd']
                    print(f"yes {cripto.nombre.upper()}: $ {cripto.precio_actual}")
                else:
                    print(f" no se encontro '{cripto.nombre}' - veririca que sea el ID correcto")
                    print(f" ejemplos correctos: 'bitcoin', 'ethreum', 'solana'")
                    cripto.precio_actual = 0
    
        except requests.exceptions.Timeout:
            print(f" Timeout al consultar API - intenta de nuevo")
        except request.exception.RequestException as e:
            print(f" error de red: {e}")
        except Exception as e:
            print(f" error inesperado: {e}")                    
                    
                                 
                
    def obtener_cantidad_criptos(self):
        """metodo que retorna la cantidad de criptos"""
        return len(self.criptos)
    
    def to_dict(self):
        """convertir objeto a diccionario para usar en templates"""
        return {
            'nombre': self.nombre,
            'fecha_creacion': self.fecha_creacion,
            'criptos': [cripto.to_dict() for cripto in self.criptos]
        }


class GestorPortafolios:
    """clase que gestiona múltiples portafolios"""
    
    def __init__(self):
        self.portafolios = [] 
        self.cargar_desde_archivo()  
    
    def crear_portafolio(self, nombre):
        """metodo para crear un nuevo portafolio"""
        nuevo_portafolio = Portafolio(nombre)
        self.portafolios.append(nuevo_portafolio)
        self.guardar_en_archivo()
    
    def eliminar_portafolio(self, index):
        """metodo para eliminar un portafolio"""
        if 0 <= index < len(self.portafolios):
            self.portafolios.pop(index)
            self.guardar_en_archivo() 
    
    def obtener_portafolio(self, index):
        """metodo para obtener un portafolio especifico"""
        if 0 <= index < len(self.portafolios):
            return self.portafolios[index]
        return None
    
    def actualizar_todos_precios(self):
        """metodo para actualizar precios de todos los portafolios"""
        print(" actualizando precios de todos los portafolios. . .")
        for i, portafolio in enumerate(self.portafolios):
            print(f" Portafolio: {portafolio.nombre}")
            portafolio.actualizar_precios()
            
            #metemos delay para evitar el rate limiting 
            if i < len(self.portafolios) - 1: 
                time.sleep(0.5)
                
        print(f" actualizacion de precios completada")
    
    def to_dict_list(self):
        """convertir lista de portafolios a diccionarios"""
        return [portafolio.to_dict() for portafolio in self.portafolios]
    
    def guardar_en_archivo(self):
        """metodo para guardar portafolios en archivo JSON"""
        try:
            datos = []
            for portafolio in self.portafolios:
                datos_portafolio = {
                    'nombre': portafolio.nombre,
                    'fecha_creacion': portafolio.fecha_creacion,
                    'criptos': []
                }
                for cripto in portafolio.criptos:
                    datos_portafolio['criptos'].append({
                        'nombre': cripto.nombre,
                        'cantidad': cripto.cantidad,
                        'precio_compra': cripto.precio_compra
                    })
                datos.append(datos_portafolio)
            
            with open(ARCHIVO_DATOS, 'w') as archivo:
                json.dump(datos, archivo, indent=4)
            print(f"Datos guardados en {ARCHIVO_DATOS}")
        except Exception as e:
            print(f"Error al guardar: {e}")
    
    def cargar_desde_archivo(self):
        """metodo para cargar portafolios desde archivo JSON"""
        if not os.path.exists(ARCHIVO_DATOS):
            print("No existe archivo de datos, creando uno nuevo...")
            return
        
        try:
            with open(ARCHIVO_DATOS, 'r') as archivo:
                datos = json.load(archivo)
            
            self.portafolios = []
            for datos_portafolio in datos:
                portafolio = Portafolio(datos_portafolio['nombre'])
                portafolio.fecha_creacion = datos_portafolio['fecha_creacion']
                
                for datos_cripto in datos_portafolio['criptos']:
                    portafolio.agregar_cripto(
                        datos_cripto['nombre'],
                        datos_cripto['cantidad'],
                        datos_cripto['precio_compra']
                    )
                
                self.portafolios.append(portafolio)
            
            print(f" Datos cargados desde {ARCHIVO_DATOS}")
        except Exception as e:
            print(f" Error al cargar: {e}")


# INSTANCIA GLOBAL DEL GESTOR
# ============================================
gestor = GestorPortafolios()


# RUTAS DE FLASK
# ============================================

@app.route('/')
def home():
    """pagina principal - actualiza precios cada vez que se accede"""
    gestor.actualizar_todos_precios()
    return render_template('index.html', portafolios=gestor.to_dict_list())


@app.route('/crear_portafolio', methods=['POST'])
def crear_portafolio():
    """ruta para crear un nuevo portafolio"""
    nombre = request.form.get('nombre')
    if nombre:
        gestor.crear_portafolio(nombre)
    return redirect(url_for('home'))


@app.route('/agregar/<int:portafolio_index>', methods=['POST'])
def agregar(portafolio_index):
    """Ruta para agregar una cripto a un portafolio"""
    portafolio = gestor.obtener_portafolio(portafolio_index)
    
    nombre_str = request.form.get('nombre')
    cantidad_str = request.form.get('cantidad')
    precio_compra_str = request.form.get('precio_compra')
    
    if portafolio and nombre_str and cantidad_str and precio_compra_str:
        try:
            cantidad = float(cantidad_str)
            precio_compra = float(precio_compra_str)

            portafolio.agregar_cripto(nombre_str, cantidad, precio_compra)
            portafolio.actualizar_precios()
            gestor.guardar_en_archivo()
        
        except ValueError as e: 
            print(f"Error de conversion: {e}. Asegurese de no errarle a los numeros.") 
            
    return redirect(url_for('home')+ f'#portafolio-{portafolio_index}')
            
            
            
@app.route('/eliminar/<int:portafolio_index>/<int:cripto_index>', methods=['POST'])
def eliminar(portafolio_index, cripto_index):
    """Ruta para eliminar una cripto de un portafolio"""
    portafolio = gestor.obtener_portafolio(portafolio_index)
    
    if portafolio:
        portafolio.eliminar_cripto(cripto_index)
        gestor.guardar_en_archivo() 
    
    return redirect(url_for('home') + f'#detalle-{portafolio_index}')



@app.route('/eliminar_portafolio/<int:index>', methods=['POST'])
def eliminar_portafolio(index):
    """Ruta para eliminar un portafolio completo"""
    gestor.eliminar_portafolio(index)
    return redirect(url_for('home'))


if __name__ == '__main__':
    app.run(debug=True)
