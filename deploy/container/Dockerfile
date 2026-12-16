# The cm-kit image: the kit's own wheels on a slim Python, run as a user that isn't root
# (Phase 11, step 11.1). Build it from the repository's top, after the wheels are in dist/:
#
#   docker build -f deploy/container/Dockerfile -t cm-kit:<version> .
#
# The SQL Server driver is python-tds, plain Python, so the image needs no ODBC driver. The
# wheels' own dependencies come from the index the build can reach; on a closed network, put
# them in dist/ beside the kit's wheels.
# The base image, by default Docker Hub's official Python. A closed network names its own
# registry's copy, and CI the same image from Amazon's public mirror of Docker Hub's library:
#   --build-arg BASE=public.ecr.aws/docker/library/python:3.13-slim
ARG BASE=python:3.13-slim
FROM ${BASE}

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
