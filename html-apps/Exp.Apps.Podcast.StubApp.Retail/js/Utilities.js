(function () {
    "use strict";
    window.Utilities = {
        isNetworkAvailable: function isNetworkAvailable() {
            var internetProfile = Windows.Networking.Connectivity.NetworkInformation.getInternetConnectionProfile();
            return internetProfile &&
                internetProfile.getNetworkConnectivityLevel() === Windows.Networking.Connectivity.NetworkConnectivityLevel.internetAccess;
        },

        launchStore: function launchStore() {
            var familyName = Windows.ApplicationModel.Package.current.id.familyName;
            var uri = new Windows.Foundation.Uri("ms-windows-store://pdp/?PFN=" + familyName);

            Windows.System.Launcher.launchUriAsync(uri).done(
                function navigationComplete(successfulLaunch) {
                    if (successfulLaunch) {
                        //do nothing, closing the app will generate a watson
                    }
                },
                function error() {
                    // do nothing
                });
        },

        loadConfiguration: function loadConfiguration() {
            window.configuration = Utilities.loadJSON("/configuration.json");
        },

        loadJSON: function loadJSON(path) {
            var jsonObject = null;
            try {
                var request = new XMLHttpRequest();
                request.open("GET", path, false /*async*/);
                request.send();
                jsonObject = JSON.parse(request.responseText);
            } catch (exception) {
                MSApp.terminateApp(new Error("JSON load or parse error"));
            }

            return jsonObject;
        }
    }
})();