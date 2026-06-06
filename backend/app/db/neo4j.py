from neo4j import GraphDatabase, Driver

from ..config import settings


_driver: Driver | None = None


def get_driver() -> Driver:
	global _driver
	if _driver is None:
		try:
			_driver = GraphDatabase.driver(
				settings.NEO4J_URI,
				auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
			)
			_driver.verify_connectivity()
		except Exception as e:
			print(f"WARNING: Could not connect to Neo4j: {e}")
			_driver = None
	return _driver


def close_driver():
	global _driver
	if _driver is not None:
		_driver.close()
		_driver = None



