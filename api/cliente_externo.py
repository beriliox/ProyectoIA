import httpx2

if __name__ == "__main__":
    with httpx2.Client(base_url="http://127.0.0.1:8000", timeout=15.0) as cliente:
        # 2. GET
        peticion_bienvenido = cliente.get("/bienvenido")
        print("GET /bienvenido ->", peticion_bienvenido.status_code, peticion_bienvenido.json())

        # 3. POST con entrada por consola
        pregunta = input("Escribe tu pregunta: ").strip()
        if pregunta:
            peticion_consulta = cliente.post("/consultas_v2", json={"pregunta": pregunta})
            print(
                "POST /consultas_v2 (con pregunta) ->",
                peticion_consulta.status_code,
                peticion_consulta.json(),
            )