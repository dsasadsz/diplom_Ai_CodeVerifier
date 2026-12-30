FROM node:22-bookworm-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e
RUN npm install --global --ignore-scripts --no-audit --no-fund jest@30.2.0
COPY run.sh /opt/run.sh
RUN sed -i 's/\r$//' /opt/run.sh
ENV HOME=/tmp NODE_ENV=test
USER 65532:65532
WORKDIR /tmp
ENTRYPOINT ["/bin/sh", "/opt/run.sh"]
CMD ["jest", "--config={}", "--runInBand", "--no-cache", "--colors=false", "--runTestsByPath", "/tmp/solution.test.js"]
