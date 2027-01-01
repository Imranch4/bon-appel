# Une seule image pour la page et le service : ils se lancent avec deux commandes différentes.
# L'empreinte après @ fixe la version exacte de l'image de départ.
FROM python:3.13.17-slim@sha256:d98cc29d3266e535dd9da1099688d9cb3ca4753813571e071763d17725460962

WORKDIR /application
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY requirements-application.txt .
RUN pip install --no-cache-dir -r requirements-application.txt

# Seulement ce dont l'application a besoin. Les données et les autres programmes n'entrent pas (.dockerignore).
COPY .streamlit .streamlit
COPY config/regles.toml config/
COPY app app
COPY src src

# Un compte sans droits : un programme piraté ne pourrait pas modifier l'application.
RUN useradd --no-create-home --uid 1000 lecteur
USER lecteur

ENV STREAMLIT_SERVER_PORT=8501
EXPOSE 8501
CMD ["streamlit", "run", "app/page.py"]
# Le service se lance avec une autre commande, écrite dans infra/main.tf.
