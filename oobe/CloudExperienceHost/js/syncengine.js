

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var OneDrive;
    (function (OneDrive) {
        function setOobeOneDriveOptin(optinValue) {
            return new WinJS.Promise(function (completeDispatch, errorDispatch, progressDispatch) {
                var oobeOneDriveOptin = new CloudExperienceHostBroker.SyncEngine.OOBEOneDriveOptin();
                oobeOneDriveOptin.setOOBEOneDriveOptinAsync(optinValue)
                    .done(function () { completeDispatch(); }, function (err) { errorDispatch(err); }, function (progress) { progressDispatch(progress); });
            });
        }
        OneDrive.setOobeOneDriveOptin = setOobeOneDriveOptin;

        function getOobeOneDriveOptin() {
            var oobeOneDriveOptin = new CloudExperienceHostBroker.SyncEngine.OOBEOneDriveOptin();
            return oobeOneDriveOptin.getOOBEOneDriveOptin();
        }
        OneDrive.getOobeOneDriveOptin = getOobeOneDriveOptin;
    })(CloudExperienceHost.OneDrive || (CloudExperienceHost.OneDrive = {}));
})(CloudExperienceHost || (CloudExperienceHost = {}));
