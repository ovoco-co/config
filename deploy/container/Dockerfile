# The cm-kit image: the kit's own wheels on a slim Python, run as a user that isn't root
# (Phase 11, step 11.1). Build it from the repository's top, after the wheels are in dist/:
#
#   docker build -f deploy/container/Dockerfile -t cm-kit:<version> .
#
# The SQL Server driver is python-tds, plain Python, so the image needs no ODBC driver. The
# wheels' own dependencies come from the index the build can reach; on a closed network, put
# them in dist/ beside the kit's wheels.
FROM python:3.13-slim

# The user the jobs run as; the file share's mount options name the same id.
RUN useradd --uid 1000 --create-home cm

COPY dist/*.whl /tmp/wheels/
RUN pip install --no-cache-dir --find-links /tmp/wheels \
      "kit-core[sqlserver]" cm-kit cmdb-kit \
 && rm -rf /tmp/wheels

USER 1000
WORKDIR /workspace
ENTRYPOINT ["cm"]
CMD ["--version"]
