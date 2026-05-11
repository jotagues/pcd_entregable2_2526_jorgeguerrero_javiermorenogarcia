from datetime import datetime
import pytest
from ReproduccionMusica import (
    Cancion, Artista, Playlist, Catalogo, SesionEscucha,
    SonorosHandler, SentimentalesHandler, BusquedaAlfabetica,
    BusquedaTemporal, BusquedaAleatoria, RecomendadorBase,
    ArtistaDecorator, PlaylistDecorator, SistemaRecomendacion,
    CancionNoEncontradaError, EstadisticosInsuficientesError
)


@pytest.fixture
def datos_prueba():
    now = datetime.now()
    c1 = Cancion(1, "A_Title", now, {"ritmo": 0.5}, {"felicidad": 0.8})
    c2 = Cancion(2, "B_Title", now, {"ritmo": 0.7}, {"felicidad": 0.4})
    
    cat = Catalogo()
    cat.canciones.extend([c1, c2])
    cat.artistas.append(Artista("Artist_A", now, [c1, c2]))
    cat.playlists.append(Playlist("Playlist_A", now, [c1]))
    
    sesion = SesionEscucha(limite_canciones=5)
    sesion.agregar_escucha(c1, now)
    
    return {"c1": c1, "c2": c2, "cat": cat, "sesion": sesion, "now": now}




#Test para la clase Cancion
def test_cancion(datos_prueba):
    """Prueba que la canción devuelve correctamente sus atributos directos."""
    cancion = datos_prueba["c1"]
    assert cancion.get_sonoros_medios()["ritmo"] == 0.5
    assert cancion.get_sentimentales_medios()["felicidad"] == 0.8


#Test para la clase Artista
def test_artista(datos_prueba):
    """Prueba la funcionalidad principal: el cálculo de la media de sus canciones contenidas."""
    artista = datos_prueba["cat"].artistas[0]
    # Media de ritmo entre 0.5 y 0.7 es 0.6
    assert pytest.approx(artista.get_sonoros_medios()["ritmo"]) == 0.6


# Test para la clase Playlist
def test_playlist(datos_prueba):
    """Prueba el cálculo medio de atributos sentimentales en una playlist."""
    playlist = datos_prueba["cat"].playlists[0]
    assert playlist.get_sentimentales_medios()["felicidad"] == 0.8


#Test para la clase Cataloago
def test_catalogo():
    """Prueba que el catálogo inicializa correctamente sus tres listas independientes."""
    cat = Catalogo()
    assert isinstance(cat.canciones, list)
    assert isinstance(cat.artistas, list)
    assert isinstance(cat.playlists, list)


#Test para la clase SesionEscucha
def test_sesion_escucha(datos_prueba):
    """Prueba que la sesión respeta el límite de ventana (desplaza las antiguas)."""
    sesion = SesionEscucha(limite_canciones=2)
    c = datos_prueba["c1"]
    now = datos_prueba["now"]
    
    sesion.agregar_escucha(c, now)
    sesion.agregar_escucha(c, now)
    sesion.agregar_escucha(datos_prueba["c2"], now) # Debe expulsar la primera
    
    assert len(sesion.historial) == 2
    assert sesion.canciones_objetos[-1].id == 2


#Test para la clase SonorosHandler
def test_sonoros_handler(datos_prueba):
    """Prueba la cadena de responsabilidad calculando medias y desviaciones sonoras."""
    sesion = datos_prueba["sesion"]
    sesion.agregar_escucha(datos_prueba["c2"], datos_prueba["now"])
    
    handler = SonorosHandler()
    handler.procesar(sesion)
    
    assert "ritmo" in sesion.estadisticos_sonoros["media"]
    assert pytest.approx(sesion.estadisticos_sonoros["media"]["ritmo"]) == 0.6


#Test para la clase SentimentalesHandler
def test_sentimentales_handler(datos_prueba):
    """Prueba el cálculo secuencial de estadísticos sentimentales."""
    sesion = datos_prueba["sesion"]
    handler = SentimentalesHandler()
    handler.procesar(sesion)
    
    assert sesion.estadisticos_sentimentales["media"]["felicidad"] == 0.8


#Test para la clase BusquedaAlfabetica
def test_busqueda_alfabetica(datos_prueba):
    """Prueba la estrategia ordenando de A-Z y encontrando match."""
    # Pre-calculamos estadísticos en la sesión para forzar el match
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    estrategia = BusquedaAlfabetica()
    resultado = estrategia.buscar(datos_prueba["cat"].canciones, sesion)
    
    assert resultado is not None
    assert resultado.titulo == "A_Title"


#Test para la clase BusquedaTemporal
def test_busqueda_temporal(datos_prueba):
    """Prueba la estrategia buscando desde el más nuevo al más antiguo."""
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    estrategia = BusquedaTemporal()
    resultado = estrategia.buscar(datos_prueba["cat"].canciones, sesion)
    assert resultado is not None


#Test para la clase BusquedaAleatoria
def test_busqueda_aleatoria(datos_prueba):
    """Prueba que la búsqueda aleatoria devuelve un elemento válido si hay match."""
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    estrategia = BusquedaAleatoria()
    resultado = estrategia.buscar(datos_prueba["cat"].canciones, sesion)
    assert resultado in datos_prueba["cat"].canciones


#Test para la clase RecomendadorBase
def test_recomendador_base(datos_prueba):
    """Prueba que el recomendador base devuelve estrictamente un dict con 'canción'."""
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    rec = RecomendadorBase(BusquedaAlfabetica())
    res = rec.recomendar(datos_prueba["cat"], sesion)
    
    assert "canción" in res
    assert "artista" not in res


#Test para la clase ArtistaDecorator
def test_artista_decorator(datos_prueba):
    """Prueba el patrón decorador verificando que se añade la clave 'artista'."""
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    base = RecomendadorBase(BusquedaAlfabetica())
    decorado = ArtistaDecorator(base, BusquedaAlfabetica())
    res = decorado.recomendar(datos_prueba["cat"], sesion)
    
    assert "canción" in res
    assert "artista" in res


#Test para la clase PlaylistDecorator
def test_playlist_decorator(datos_prueba):
    """Prueba el patrón decorador verificando que se añade la clave 'playlist'."""
    sesion = datos_prueba["sesion"]
    handler = SonorosHandler()
    handler.set_next(SentimentalesHandler())
    handler.procesar(sesion)
    
    base = RecomendadorBase(BusquedaAlfabetica())
    decorado = PlaylistDecorator(base, BusquedaAlfabetica())
    res = decorado.recomendar(datos_prueba["cat"], sesion)
    
    assert "playlist" in res


def test_sistema_recomendacion(datos_prueba):
    """Prueba la funcionalidad principal del sistema: Singleton por usuario y manejo de excepciones."""
    SistemaRecomendacion.reiniciar_instancias()
    cat = datos_prueba["cat"]
    sys1 = SistemaRecomendacion(99, cat)
    sys2 = SistemaRecomendacion(99, cat)
    
    assert sys1 is sys2

    cat_actualizado = Catalogo()
    sys3 = SistemaRecomendacion(99, cat_actualizado)
    assert sys3 is sys1
    assert sys1.catalogo is cat_actualizado
    sys1.catalogo = cat
    
    sys1.procesar_escucha(9999, datos_prueba["now"]) 
    
    sys_vacio = SistemaRecomendacion(100, cat)
    sys_vacio.sesion.canciones_objetos = [] 
    
    with pytest.raises(EstadisticosInsuficientesError):
        sys_vacio.obtener_recomendacion()
