FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
RUN python -m pip install --no-cache-dir --disable-pip-version-check pytest==9.2.0
COPY run.sh /opt/run.sh
RUN sed -i 's/\r$//' /opt/run.sh
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 65532:65532
WORKDIR /tmp
ENTRYPOINT ["/bin/sh", "/opt/run.sh"]
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "--color=no", "test_solution.py"]
