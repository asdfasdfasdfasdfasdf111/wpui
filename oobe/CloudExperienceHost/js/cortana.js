

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var Cortana;
    (function (Cortana) {
        function setCortanaOptin(optinValue) {
            return new WinJS.Promise(function (completeDispatch, errorDispatch, progressDispatch) {
                var cortanaManager = new CloudExperienceHostBroker.Cortana.OOBECortanaManager();
                cortanaManager.setCortanaOptinAsync(optinValue)
                    .done(function () { completeDispatch(); }, function (err) { errorDispatch(err); }, function (progress) { progressDispatch(progress); });
            });
        }
        Cortana.setCortanaOptin = setCortanaOptin;

        
        function localizedStrings() {
            var cortanaResources = {};
            var keyList = ['cortanaIntro', 'cortanaPersonaText', 'cortanaPersonaText2', 'cortanaPersonaText3', 'cortanaContent', 'setCortanaOptOut', 'privacyStatement', 'cortanaNextButton'];
            var i = 0;
            for (i = 0; i < keyList.length; i++) {
                var resourceId = '/cortana/' + keyList[i];
                cortanaResources[keyList[i]] = WinJS.Resources.getString(resourceId).value;
            }
            return JSON.stringify(cortanaResources);
        }
        Cortana.localizedStrings = localizedStrings;

    })(CloudExperienceHost.Cortana || (CloudExperienceHost.Cortana = {}));
})(CloudExperienceHost || (CloudExperienceHost = {}));
