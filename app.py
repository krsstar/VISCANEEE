from viscane import DEFAULT_PORT, create_app

app = create_app()


if __name__ == "__main__":
    app.run(debug=True, port=DEFAULT_PORT)
