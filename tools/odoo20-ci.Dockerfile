# Test-only image. No third-party browser dependency is added to the Odoo module.
FROM odoo:20.0
USER root
RUN curl --fail --silent --show-error --location https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o /tmp/chrome.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends /tmp/chrome.deb \
    && rm -f /tmp/chrome.deb \
    && rm -rf /var/lib/apt/lists/*
USER odoo
