

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var XboxTcuiContext = (function () {
        function XboxTcuiContext(context) {
            this._context = context;
        }
        XboxTcuiContext.prototype.reportCompleted = function (valueSet) {
            this._context.asyncOperation.complete(valueSet);
        };
        return XboxTcuiContext;
    })();
    CloudExperienceHost.XboxTcuiContext = XboxTcuiContext;
})(CloudExperienceHost || (CloudExperienceHost = {}));
