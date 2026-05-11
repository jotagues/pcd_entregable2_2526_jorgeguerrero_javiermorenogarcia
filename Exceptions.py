
class SistemaRecomendacionError(Exception):
    """Clase base para excepciones del sistema de recomendación."""
    pass

class CancionNoEncontradaError(SistemaRecomendacionError):
    """Se lanza cuando se intenta procesar una escucha con un ID inexistente."""
    pass

class CatalogoVacioError(SistemaRecomendacionError):
    """Se lanza cuando se intenta buscar en una lista de catálogo vacía."""
    pass

class EstadisticosInsuficientesError(SistemaRecomendacionError):
    """Se lanza cuando se intenta recomendar sin haber escuchado suficientes canciones."""
    pass