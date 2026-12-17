(function () {
    "use strict";

    var resources = new Windows.ApplicationModel.Resources.ResourceLoader();

    function setTextContent(elementId, stringId) {
        document.getElementById(elementId).textContent = resources.getString(stringId);
    }

    function updateUserInterface() {
        setTextContent("applicationName", configuration.applicationNameStringId);
        setTextContent("disclaimer", configuration.disclaimerStringId);
        setTextContent("autoUpdateHelp", configuration.autoUpdateHelpStringId);
        setTextContent("storeButton", configuration.storeButtonStringId);
        setTextContent("dataConnectionText", configuration.dataConnectionTextStringId);
    }

    document.addEventListener("DOMContentLoaded", function domContentLoaded() {
        Utilities.loadConfiguration();

        updateUserInterface();

        document.getElementById("storeButton").onclick = Utilities.launchStore;

        if (Utilities.isNetworkAvailable()) {
            Utilities.launchStore();
        }
    }.bind(this));
})();