const solrTarget = process.env.SOLR_PROXY_TARGET || "http://localhost:8983";

module.exports = {
  "/solr": {
    target: solrTarget,
    secure: false,
    changeOrigin: true,
    logLevel: "debug",
  },
};
