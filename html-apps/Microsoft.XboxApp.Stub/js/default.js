(function () {
    "use strict";
    function setTextContent(elementId, stringId) {
        var resources = new Windows.ApplicationModel.Resources.ResourceLoader();
        document.getElementById(elementId).textContent = resources.getString(stringId);
    }

    function updateUserInterface() {
        setTextContent("applicationName", configuration.applicationNameStringId);
        setTextContent("applicationDescription", configuration.applicationDescriptionStringId);
        setTextContent("disclaimer", configuration.disclaimerStringId);
        setTextContent("storeButton", configuration.storeButtonStringId);
        setTextContent("dataConnectionText", configuration.dataConnectionTextStringId);
        setTextContent("checkInternetText", configuration.checkInternetTextStringId)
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