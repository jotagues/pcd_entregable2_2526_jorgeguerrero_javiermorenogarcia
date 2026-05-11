import asyncio
import math
import random
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Any, Optional

from Exceptions import SistemaRecomendacionError, CancionNoEncontradaError, CatalogoVacioError, EstadisticosInsuficientesError


class Cancion:
    def __init__(self, id_cancion: int, titulo: str, fecha_creacion: datetime, 
                 sonoros: Dict[str, float], sentimentales: Dict[str, float]):
        self.id = id_cancion
        self.titulo = titulo
        self.fecha_creacion = fecha_creacion
        self.sonoros = sonoros              
        self.sentimentales = sentimentales  

    def get_sonoros_medios(self) -> Dict[str, float]:
        return self.sonoros

    def get_sentimentales_medios(self) -> Dict[str, float]:
        return self.sentimentales

    def __repr__(self):
        return f"Cancion({self.titulo})"





class Artista:
    def __init__(self, nombre: str, fecha_nacimiento: datetime, canciones: list):
        self.nombre = nombre
        self.fecha_nacimiento = fecha_nacimiento
        self.canciones = canciones  #

    def get_sonoros_medios(self) -> dict:
        if not self.canciones:
            return {}
        claves = self.canciones[0].sonoros.keys()
        return {k: sum(map(lambda c: c.sonoros.get(k, 0.0), self.canciones)) / len(self.canciones) for k in claves}

    def get_sentimentales_medios(self) -> dict:
        if not self.canciones:
            return {}
        claves = self.canciones[0].sentimentales.keys()
        return {k: sum(map(lambda c: c.sentimentales.get(k, 0.0), self.canciones)) / len(self.canciones) for k in claves}

    def __str__(self):
        return self.nombre

    def __repr__(self):
        return f"Artista('{self.nombre}')"


class Playlist:
    def __init__(self, titulo: str, fecha_creacion: datetime, canciones: list):
        self.titulo = titulo
        self.fecha_creacion = fecha_creacion
        self.canciones = canciones  


    def get_sonoros_medios(self) -> dict:
        if not self.canciones:
            return {}
        claves = self.canciones[0].sonoros.keys()
        return {k: sum(map(lambda c: c.sonoros.get(k, 0.0), self.canciones)) / len(self.canciones) for k in claves}

    def get_sentimentales_medios(self) -> dict:
        if not self.canciones:
            return {}
        claves = self.canciones[0].sentimentales.keys()
        return {k: sum(map(lambda c: c.sentimentales.get(k, 0.0), self.canciones)) / len(self.canciones) for k in claves}

    def __str__(self):
        return self.titulo

    def __repr__(self):
        return f"Playlist('{self.titulo}')"
    
class Catalogo:
    def __init__(self):
        self.canciones: List[Cancion] = []
        self.artistas: List[Artista] = []
        self.playlists: List[Playlist] = []



# 2.R2 Chain of Responsibility


class SesionEscucha:
    def __init__(self, limite_canciones: int = 10):
        self.historial: List[Tuple[int, datetime]] = []
        self.canciones_objetos: List[Cancion] = []
        self.limite = limite_canciones
        self.estadisticos_sonoros: Dict[str, Dict[str, float]] = {"media": {}, "desv": {}}
        self.estadisticos_sentimentales: Dict[str, Dict[str, float]] = {"media": {}, "desv": {}}

    def agregar_escucha(self, cancion: Cancion, fecha_hora: datetime):
        self.historial.append((cancion.id, fecha_hora))
        self.canciones_objetos.append(cancion)
        if len(self.historial) > self.limite:
            self.historial.pop(0)
            self.canciones_objetos.pop(0)


class EstadisticosHandler(ABC):
    """Patrón Chain of Responsibility para cálculo secuencial."""
    def __init__(self, next_handler: Optional['EstadisticosHandler'] = None):
        self._next_handler = next_handler

    def set_next(self, handler: 'EstadisticosHandler') -> 'EstadisticosHandler':
        self._next_handler = handler
        return handler

    @abstractmethod
    def procesar(self, sesion: SesionEscucha):
        if self._next_handler:
            self._next_handler.procesar(sesion)

    protected_helper_std = lambda self, valores, media: math.sqrt(sum(map(lambda x: (x - media)**2, valores)) / len(valores)) if len(valores) > 1 else 0.0


class SonorosHandler(EstadisticosHandler):
    def procesar(self, sesion: SesionEscucha):
        if not sesion.canciones_objetos:
            super().procesar(sesion)
            return

        claves = sesion.canciones_objetos[0].sonoros.keys()
        for k in claves:
            valores = list(map(lambda c: c.sonoros.get(k, 0.0), sesion.canciones_objetos))
            media = sum(valores) / len(valores)
            desv = self.protected_helper_std(valores, media)
            sesion.estadisticos_sonoros["media"][k] = media
            sesion.estadisticos_sonoros["desv"][k] = desv
        
        super().procesar(sesion)


class SentimentalesHandler(EstadisticosHandler):
    def procesar(self, sesion: SesionEscucha):
        if not sesion.canciones_objetos:
            super().procesar(sesion)
            return

        claves = sesion.canciones_objetos[0].sentimentales.keys()
        for k in claves:
            valores = list(map(lambda c: c.sentimentales.get(k, 0.0), sesion.canciones_objetos))
            media = sum(valores) / len(valores)
            desv = self.protected_helper_std(valores, media)
            sesion.estadisticos_sentimentales["media"][k] = media
            sesion.estadisticos_sentimentales["desv"][k] = desv
        
        super().procesar(sesion)

# 3. (R4) Strategy


def hace_match(item: Any, sesion: SesionEscucha, tolerancia: float = 0.25) -> bool:
    """Función auxiliar para determinar si un ítem encaja con la sesión actual."""
    if not sesion.estadisticos_sonoros["media"] or not sesion.estadisticos_sentimentales["media"]:
        return False
    
    sonoros_item = item.get_sonoros_medios()
    sentimentales_item = item.get_sentimentales_medios()
    if not sonoros_item or not sentimentales_item:
        return False

    diff_sonora = sum(abs(sonoros_item.get(k, 0) - sesion.estadisticos_sonoros["media"].get(k, 0)) 
                      for k in sonoros_item) / len(sonoros_item)
    diff_sent = sum(abs(sentimentales_item.get(k, 0) - sesion.estadisticos_sentimentales["media"].get(k, 0)) 
                    for k in sentimentales_item) / len(sentimentales_item)
    
    return (diff_sonora <= tolerancia) and (diff_sent <= tolerancia)


class EstrategiaBusqueda(ABC):
    @abstractmethod
    def buscar(self, items: List[Any], sesion: SesionEscucha) -> Optional[Any]:
        pass


class BusquedaAlfabetica(EstrategiaBusqueda):
    def buscar(self, items: List[Any], sesion: SesionEscucha) -> Optional[Any]:
        items_ordenados = sorted(items, key=lambda x: x.titulo if hasattr(x, 'titulo') else x.nombre)
        coincidencias = filter(lambda item: hace_match(item, sesion), items_ordenados)
        return next(coincidencias, None)


class BusquedaTemporal(EstrategiaBusqueda):
    def buscar(self, items: List[Any], sesion: SesionEscucha) -> Optional[Any]:
        items_ordenados = sorted(
            items, 
            key=lambda x: x.fecha_creacion if hasattr(x, 'fecha_creacion') else x.fecha_nacimiento, 
            reverse=True
        )
        coincidencias = filter(lambda item: hace_match(item, sesion), items_ordenados)
        return next(coincidencias, None)


class BusquedaAleatoria(EstrategiaBusqueda):
    def buscar(self, items: List[Any], sesion: SesionEscucha) -> Optional[Any]:
        if not items:
            return None
        items_copia = list(items)
        random.shuffle(items_copia)
        for item in items_copia:
            if hace_match(item, sesion):
                return item
        return None


# 4. (R3) Decorador

class RecomendadorComponent(ABC):
    @abstractmethod
    def recomendar(self, catalogo: Catalogo, sesion: SesionEscucha) -> Dict[str, Any]:
        pass


class RecomendadorBase(RecomendadorComponent):
    def __init__(self, estrategia: EstrategiaBusqueda):
        self.estrategia = estrategia

    def recomendar(self, catalogo: Catalogo, sesion: SesionEscucha) -> Dict[str, Any]:
        resultado = {}
        cancion = self.estrategia.buscar(catalogo.canciones, sesion)
        if cancion:
            resultado["canción"] = cancion
        return resultado


class RecomendadorDecorator(RecomendadorComponent):
    def __init__(self, componente: RecomendadorComponent, estrategia: EstrategiaBusqueda):
        self._componente = componente
        self.estrategia = estrategia

    @abstractmethod
    def recomendar(self, catalogo: Catalogo, sesion: SesionEscucha) -> Dict[str, Any]:
        return self._componente.recomendar(catalogo, sesion)


class ArtistaDecorator(RecomendadorDecorator):
    def recomendar(self, catalogo: Catalogo, sesion: SesionEscucha) -> Dict[str, Any]:
        respuestas = super().recomendar(catalogo, sesion)
        artista = self.estrategia.buscar(catalogo.artistas, sesion)
        if artista:
            respuestas["artista"] = artista
        return respuestas


class PlaylistDecorator(RecomendadorDecorator):
    def recomendar(self, catalogo: Catalogo, sesion: SesionEscucha) -> Dict[str, Any]:
        respuestas = super().recomendar(catalogo, sesion)
        playlist = self.estrategia.buscar(catalogo.playlists, sesion)
        if playlist:
            respuestas["playlist"] = playlist
        return respuestas



# 5.(R1) Singleton

class SistemaRecomendacion:
    _instancias: Dict[int, 'SistemaRecomendacion'] = {}

    def __new__(cls, id_usuario: int, catalogo: Catalogo):
        if id_usuario not in cls._instancias:
            instancia = super(SistemaRecomendacion, cls).__new__(cls)
            cls._instancias[id_usuario] = instancia
            instancia._inicializar(id_usuario, catalogo)
        else:
            cls._instancias[id_usuario].catalogo = catalogo
        return cls._instancias[id_usuario]

    @classmethod
    def reiniciar_instancias(cls):
        cls._instancias.clear()

    def _inicializar(self, id_usuario: int, catalogo: Catalogo):
        self.id_usuario = id_usuario
        self.catalogo = catalogo
        self.sesion = SesionEscucha()
        
        self.cadena_estadisticos = SonorosHandler()
        self.cadena_estadisticos.set_next(SentimentalesHandler())
        
        self.estrategia_actual: EstrategiaBusqueda = BusquedaAleatoria()
        self.recomendador: RecomendadorComponent = RecomendadorBase(self.estrategia_actual)

    def configurar(self, estrategia: EstrategiaBusqueda, incluir_artistas: bool = False, incluir_playlists: bool = False):
        """Permite cambiar la estrategia y envolver con decoradores dinámicamente."""
        self.estrategia_actual = estrategia
        rec: RecomendadorComponent = RecomendadorBase(self.estrategia_actual)
        if incluir_artistas:
            rec = ArtistaDecorator(rec, self.estrategia_actual)
        if incluir_playlists:
            rec = PlaylistDecorator(rec, self.estrategia_actual)
        
        self.recomendador = rec

    def procesar_escucha(self, id_cancion: int, fecha_hora: datetime):
        try:
            coincidencias = list(filter(lambda c: c.id == id_cancion, self.catalogo.canciones))
            if not coincidencias:
                raise CancionNoEncontradaError(f"La canción con ID {id_cancion} no existe en el catálogo.")
            
            cancion = coincidencias[0]
            self.sesion.agregar_escucha(cancion, fecha_hora)
            self.cadena_estadisticos.procesar(self.sesion)
            
        except CancionNoEncontradaError as e:
            print(f"[LOG ERROR CAPTURADO]: {e}. Ignorando escucha para la sesión.")
        except Exception as e:
            raise SistemaRecomendacionError(f"Error inesperado durante el procesamiento: {e}") from e

    def obtener_recomendacion(self) -> dict:
        if not self.sesion.canciones_objetos:
            raise EstadisticosInsuficientesError("El usuario debe escuchar al menos una canción antes de recibir recomendaciones.")
        return self.recomendador.recomendar(self.catalogo, self.sesion)



# 6. Asincrona 

def poblar_catalogo_aleatorio() -> Catalogo:
    """Genera datos puramente aleatorios para probar el sistema."""
    cat = Catalogo()
    now = datetime.now()
    
    for i in range(1, 21):
        sonoros = {"ritmo": random.random(), "tono": random.random(), "escala": random.random()}
        sent = {"felicidad": random.random(), "energia": random.random(), "bailabilidad": random.random()}
        cat.canciones.append(Cancion(i, f"Canción_{i}", now - timedelta(days=random.randint(1, 1000)), sonoros, sent))
    
    cat.artistas.append(Artista("Artista_A", now - timedelta(days=10000), cat.canciones[0:7]))
    cat.artistas.append(Artista("Artista_B", now - timedelta(days=8000), cat.canciones[7:14]))
    cat.artistas.append(Artista("Artista_C", now - timedelta(days=5000), cat.canciones[14:20]))
    
    cat.playlists.append(Playlist("Playlist_Relax", now - timedelta(days=10), [cat.canciones[0], cat.canciones[8], cat.canciones[15]]))
    cat.playlists.append(Playlist("Playlist_Gym", now - timedelta(days=2), [cat.canciones[3], cat.canciones[12], cat.canciones[18]]))
    
    return cat


async def simular_usuario_escuchando(id_usuario: int, catalogo: Catalogo, delay: float):
    """Subrutina asíncrona que simula a un usuario enviando escuchas en tiempo real."""
    print(f"--> Iniciando sesión asíncrona para Usuario {id_usuario}")
    sistema = SistemaRecomendacion(id_usuario, catalogo)
    
    if id_usuario == 1:
        sistema.configurar(BusquedaTemporal(), incluir_artistas=True, incluir_playlists=False)
    else:
        sistema.configurar(BusquedaAlfabetica(), incluir_artistas=True, incluir_playlists=True)

    for _ in range(3):
        await asyncio.sleep(delay)
        id_escucha = random.randint(1, 20)
        sistema.procesar_escucha(id_escucha, datetime.now())
        print(f"[Usuario {id_usuario}] Escuchó ID {id_escucha}. Estadísticos actualizados.")

    recs = sistema.obtener_recomendacion()
    print(f"\n[RESULTADO USUARIO {id_usuario}] Recomendaciones generadas:")
    for clave, item in recs.items():
        print(f"   - {clave.capitalize()}: {item}")
    print("-" * 50)


async def main_async():
    catalogo = poblar_catalogo_aleatorio()
    print("Catálogo generado exitosamente. Iniciando concurrencia asíncrona de usuarios...\n")
    
    await asyncio.gather(
        simular_usuario_escuchando(id_usuario=1, catalogo=catalogo, delay=0.5),
        simular_usuario_escuchando(id_usuario=2, catalogo=catalogo, delay=0.3)
    )

    sys_a = SistemaRecomendacion(1, catalogo)
    sys_b = SistemaRecomendacion(1, catalogo)
    print(f"¿Ambas referencias del Usuario 1 apuntan al mismo objeto en memoria?: {sys_a is sys_b}")


if __name__ == "__main__":
    asyncio.run(main_async())
