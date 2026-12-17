
"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var StringResources;
    (function (StringResources) {
        function getRetailDemoStrings() {
            return makeResourceObject("retailDemo", [
                "rdamTitle",
                "rdamText",
                "racLegend",
                "skuLegend",
                "errorInvalidRac",
                "errorRequestTimeout",
                "msaTitle",
                "msaText",
                "signInLink",
                "nextButton",
                "finishButton"
            ]);
        }
        StringResources.getRetailDemoStrings = getRetailDemoStrings;
        function makeResourceObject(fileName, keyList) {
            var resources = {};
            for (var i = 0; i < keyList.length; i++) {
                var resourceId = "/" + fileName + "/" + keyList[i];
                resources[keyList[i]] = WinJS.Resources.getString(resourceId).value;
            }
            return JSON.stringify(resources);
        }
    })(StringResources = CloudExperienceHost.StringResources || (CloudExperienceHost.StringResources = {}));
})(CloudExperienceHost || (CloudExperienceHost = {}));
