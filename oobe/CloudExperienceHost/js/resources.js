

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    (function (Resources) {
        function getStrings(resource, strings) {
            Object.keys(strings).forEach(function (id) {
                var resourceId = "/" + resource + "/" + id;
                strings[id] = WinJS.Resources.getString(resourceId).value;
            });
            return strings;
        }
        Resources.getStrings = getStrings;
    })(CloudExperienceHost.Resources || (CloudExperienceHost.Resources = {}));
    var Resources = CloudExperienceHost.Resources;
})(CloudExperienceHost || (CloudExperienceHost = {}));
