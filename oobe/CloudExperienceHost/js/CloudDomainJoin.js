

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    (function (CloudDomain) {
        function _getStorage() {
            var localSettings = Windows.Storage.ApplicationData.current.localSettings;
            var shareContainerKey = "SHARE_CONTAINER";
            var shareContainer;
            if (localSettings.containers.hasKey(shareContainerKey)) {
                shareContainer = localSettings.containers.lookup(shareContainerKey);
            } else {
                shareContainer = localSettings.createContainer(shareContainerKey, Windows.Storage.ApplicationDataCreateDisposition.always);
            }
            return shareContainer;
        }

        function _getCloudDomainWorker() {
            if (!CloudDomain.hasOwnProperty("cloudDomainJoinWorker")) {
                CloudDomain.cloudDomainJoinWorker = new CloudDomainJoin.DataModel.CloudDomainJoinWorker();
            }
            return CloudDomain.cloudDomainJoinWorker;
        }

        function isAlreadyAzureADJoined() {
            var cloudDomainJoinWorker = _getCloudDomainWorker();
            return cloudDomainJoinWorker.isAlreadyAzureADJoinedAsync();
        }
        CloudDomain.isAlreadyAzureADJoined = isAlreadyAzureADJoined;

        function configureCredentialGuarantee(credentialPromptTitle, credentialPromptCaption) {
            var cloudDomainJoinWorker = _getCloudDomainWorker();
            return cloudDomainJoinWorker.configureCredentialGuarantee(credentialPromptTitle, credentialPromptCaption);
        }
        CloudDomain.configureCredentialGuarantee = configureCredentialGuarantee;

        
        function doJoin(idToken, brokerRefreshToken, upn, mdmDiscoveryUrl, mdmResource, termsOfUseArtifact, tenantId, authorityUrl, accessLevel) {
            var storage = _getStorage();
            var cloudDomainJoinWorker = _getCloudDomainWorker();
            return cloudDomainJoinWorker.doCloudDomainJoinAsync(idToken, brokerRefreshToken, upn, mdmDiscoveryUrl, mdmResource, termsOfUseArtifact, accessLevel, tenantId, authorityUrl, storage.values);
        }
        CloudDomain.doJoin = doJoin;
        

        function doAzureADJoin(idToken, brokerRefreshToken, upn, mdmDiscoveryUrl, mdmResource, termsOfUseArtifact, tenantId, authorityUrl, accessLevel) {
            var storage = _getStorage();
            var cloudDomainJoinWorker = _getCloudDomainWorker();
            return cloudDomainJoinWorker.doAzureADJoinAsync(idToken, brokerRefreshToken, upn, mdmDiscoveryUrl, mdmResource, termsOfUseArtifact, accessLevel, tenantId, authorityUrl, storage.values);
        }
        CloudDomain.doAzureADJoin = doAzureADJoin;

        function getAuthorizationEndpoint(discoveryUrl) {
            return WinJS.xhr({ url: discoveryUrl }).then(function (response) {
                return JSON.parse(response.responseText)["authorization_endpoint"];
            });
        }
        CloudDomain.getAuthorizationEndpoint = getAuthorizationEndpoint;

        function isCancellationAllowed() {
            var allowed = true;
            if (CloudExperienceHost.getContext().host.toLowerCase() === "frx") {
                var allowedProviders = CloudExperienceHostAPI.SignInIdentities.allowedProviders;
                var signInProvidersflag = CloudExperienceHostAPI.SignInIdentityProviders;

                if (0 === (allowedProviders & signInProvidersflag.msa)) {
                    
                    allowed = false;
                }
            }
            return allowed;
        }
        CloudDomain.isCancellationAllowed = isCancellationAllowed;

        function getClientRequestId() {
            return CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().getId();
        }
        CloudDomain.getClientRequestId = getClientRequestId;

    })(CloudExperienceHost.CloudDomain || (CloudExperienceHost.CloudDomain = {}));
    var CloudDomain = CloudExperienceHost.CloudDomain;
})(CloudExperienceHost || (CloudExperienceHost = {}));
