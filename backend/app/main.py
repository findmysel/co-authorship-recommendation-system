from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:

	app = FastAPI(title="Co-authorship & Recommendation System", version="0.1.0")

	# Correct CORS: credentials=True needs explicit origins
	app.add_middleware(
		CORSMiddleware,
		allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
		allow_credentials=True,
		allow_methods=["*"],
		allow_headers=["*"],
	)

	# Routers
	from .routers import health, auth, graph, forum, ml, pipeline
	app.include_router(health.router, prefix="/api")
	app.include_router(auth.router, prefix="/api")
	app.include_router(graph.router, prefix="/api")
	app.include_router(forum.router, prefix="/api")
	app.include_router(ml.router, prefix="/api")
	app.include_router(pipeline.router, prefix="/api")

	# Favicon (avoid 404 logs)
	from fastapi.responses import Response
	@app.get("/favicon.ico", include_in_schema=False)
	async def favicon():
		return Response(content=b"", media_type="image/x-icon")

	# Global Exception Handlers
	from fastapi.exceptions import RequestValidationError
	from fastapi.responses import JSONResponse
	from fastapi import Request

	@app.exception_handler(RequestValidationError)
	async def validation_exception_handler(request: Request, exc: RequestValidationError):
		# Flatten errors into a single string for easier frontend display
		error_msgs = []
		for error in exc.errors():
			loc = " -> ".join([str(x) for x in error.get("loc", [])])
			msg = error.get("msg", "Unknown error")
			error_msgs.append(f"[{loc}]: {msg}")
		
		detail_str = "; ".join(error_msgs)
		return JSONResponse(
			status_code=422,
			content={"detail": f"数据格式错误: {detail_str}"},
			headers={
				"Access-Control-Allow-Origin": request.headers.get("origin", "*"),
				"Access-Control-Allow-Credentials": "true"
			}
		)

	@app.on_event("startup")
	async def startup_event():
		try:
			# Ensure Database Tables Exist
			from .db.postgres import engine
			from .models.user import Base
			Base.metadata.create_all(bind=engine)
			print("--- STARTUP: Database Tables Verified ---")

			from .routers.graph import load_graph_data
			print("--- STARTUP: Loading Graph Data ---")
			graph_data, _ = load_graph_data()
			count = len(graph_data.get("nodes", [])) if graph_data else 0
			print(f"--- SUCCESS: Backend ready with {count} nodes ---")
		except Exception as e:
			print(f"--- ERROR: Startup failed: {e} ---")

	return app


app = create_app()

