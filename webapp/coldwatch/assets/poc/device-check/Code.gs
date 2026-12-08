/** Independent synthetic graphics test; no monitoring access. */
function doGet() {
  return HtmlService.createHtmlOutputFromFile('Index')
    .setTitle('Coldwatch v2 Device Check')
    .addMetaTag('viewport','width=device-width, initial-scale=1');
}
