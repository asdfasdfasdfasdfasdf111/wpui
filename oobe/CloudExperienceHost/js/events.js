

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    
    var AppResult = (function () {
        function AppResult() {
        }
        AppResult.success = "success";
        AppResult.fail = "fail";
        AppResult.cancel = "cancel";
        AppResult.abort = "abort";
        return AppResult;
    })();
    CloudExperienceHost.AppResult = AppResult;

    
    var SignInIdentityProviders = (function () {
        function SignInIdentityProviders() {
        }
        SignInIdentityProviders.Local = "CXH.IDPS.Local";
        SignInIdentityProviders.MSA = "CXH.IDPS.MSA";
        SignInIdentityProviders.AAD = "CXH.IDPS.AAD";
        return SignInIdentityProviders;
    })();
    CloudExperienceHost.SignInIdentityProviders = SignInIdentityProviders;

    var Events = (function () {
        function Events() {
        }
        Events.navigate = "CloudExperienceHost.navigate";
        Events.visible = "CloudExperienceHost.visible";
        Events.goBack = "CloudExperienceHost.goBack";
        Events.done = "CloudExperienceHost.done";
        Events.showEaseOfAccessControl = "CloudExperienceHost.showEaseOfAccessControl";
        Events.loadIdentityProvider = "CloudExperienceHost.loadIdentityProvider";
        Events.postTicketToReturnUrl = "CloudExperienceHost.postTicketToReturnUrl";
        Events.postDeviceTicketToUrl = "CloudExperienceHost.postDeviceTicketToUrl";
        return Events;
    })();
    CloudExperienceHost.Events = Events;
})(CloudExperienceHost || (CloudExperienceHost = {}));
