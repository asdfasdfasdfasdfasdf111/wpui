(function () {
    "use strict";

    String.format = function () {
        if (arguments.length == 0)
            return null;

        var str = arguments[0];
        for (var i = 1; i < arguments.length; i++) {
            var re = new RegExp('\\{' + (i - 1) + '\\}', 'gm');
            str = str.replace(re, arguments[i]);
        }
        return str;
    }

    function setTextContent(elementId, stringId) {
        var resources = new Windows.ApplicationModel.Resources.ResourceLoader();
        var stringTemp = String.format(resources.getString(stringId),"<ul><li>","</li><li>","</li><li>","</li><li>","</li></ul>");
        document.getElementById(elementId).innerHTML = stringTemp;
    }

    function updateUserInterface() {
        setTextContent("applicationName", configuration.applicationNameStringId);
        setTextContent("applicationDescription", configuration.applicationDescriptionStringId);
        setTextContent("disclaimer", configuration.disclaimerStringId);
        setTextContent("clarification", configuration.clarificationStringId);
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