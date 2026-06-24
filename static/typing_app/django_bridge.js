(function () {
  'use strict';

  const config = window.TYPING_CONFIG || {};
  const originalFetch = window.fetch;

  window.fetch = function (url, options) {
    if (url === 'passages.json' && config.passagesUrl) {
      return originalFetch(config.passagesUrl, options);
    }
    return originalFetch(url, options);
  };
})();
