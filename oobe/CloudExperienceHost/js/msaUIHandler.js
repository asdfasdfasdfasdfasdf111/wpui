

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var MSAUIHandlerInternal = (function () {
        function MSAUIHandlerInternal(appView) {
            
            this._isWAMActivity = false;
            if (!CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().isStarted()) {
                CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().start("msa-wam");
                this._isWAMActivity = true;
            }
            this._appView = appView;
            this._tokenBrokerOperation = new MicrosoftAccount.TokenProvider.Core.TokenBrokerOperation();
            WinJS.Namespace.define("CloudExperienceHost.MSAUIHandler", {
                saveAuthStateAndCompleteWebFlow: this.saveAuthStateAndCompleteWebFlow.bind(this),
                getVerificationCode: this.getVerificationCode.bind(this),
                updateLogonCache: this.updateLogonCache.bind(this)
            });
        }
        MSAUIHandlerInternal.prototype.getTokenOperation = function () {
            return this._tokenBrokerOperation;
        };
        MSAUIHandlerInternal.prototype.setIsWAMActivity = function (isWAMActivity) {
            this._isWAMActivity = isWAMActivity;
        };
        MSAUIHandlerInternal.prototype.updateLogonCache = function (requestId, puid, encryptedPassword) {
        };
        MSAUIHandlerInternal.prototype.getVerificationCode = function () {
            var verificationCode = this._tokenBrokerOperation.receivedVerificationCode;
            if ((typeof (verificationCode) === 'undefined') ||
                verificationCode == "") {
                verificationCode = null;
            }
            return verificationCode;
        };
        MSAUIHandlerInternal.prototype.saveAuthStateAndCompleteWebFlow = function (status, requestId, puid, username, daToken, daTokenCreationTime, daTokenExpiryTime, sessionKey, flowToken, hr, hrInternal, sessionKeyType) {
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("saveAuthStateAndCompleteWebFlow", hr);
            this._appView.showProgress().then(function () {
                if (this._tokenBrokerOperation.stopListeningForVerificationCode != null) {
                    
                    this._tokenBrokerOperation.stopListeningForVerificationCode();
                }
                var msaTokenProvider;
                msaTokenProvider = new MicrosoftAccount.TokenProvider.Core.TokenProviderExecutor(this._tokenBrokerOperation);
                if (this._isUndefined("status", status) === true) {
                    msaTokenProvider.failAuthentication("0xc0000163", "0xc0000163"); 
                    CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("saveAuthStateAndCompleteStatus", "0xc0000163");
                    if (CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().isStarted() && this._isWAMActivity) {
                        CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().stop(CloudExperienceHost.AppResult.fail);
                    }
                    return;
                }
                if (status == CloudExperienceHost.AppResult.success) {
                    var dataFromWeb = new MicrosoftAccount.TokenProvider.Core.WebFlowResultData();
                    dataFromWeb.daToken = daToken;
                    dataFromWeb.sessionKey = sessionKey;
                    dataFromWeb.sessionKeyType = sessionKeyType;
                    dataFromWeb.daTokenCreationTime = daTokenCreationTime;
                    dataFromWeb.daTokenExpiryTime = daTokenExpiryTime;
                    dataFromWeb.flowToken = flowToken;
                    dataFromWeb.puid = puid;
                    dataFromWeb.username = username;
                    msaTokenProvider.resumeAuthentication(dataFromWeb);
                }
                else {
                    if (this._isUndefined("hr", hr) === true) {
                        hr = "0xc0000163"; 
                    }
                    msaTokenProvider.failAuthentication(hr, hrInternal);
                    this._isUndefined("hrInternal", hrInternal);
                }
                if (CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().isStarted() && this._isWAMActivity) {
                    CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().stop(JSON.stringify(status));
                }
            }.bind(this));
        };
        MSAUIHandlerInternal.prototype._isUndefined = function (paramName, param) {
            if ((typeof (param) === 'undefined')) {
                CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("isUndefined", paramName);
                return true;
            }
            return false;
        };
        return MSAUIHandlerInternal;
    })();
    CloudExperienceHost.MSAUIHandlerInternal = MSAUIHandlerInternal;
})(CloudExperienceHost || (CloudExperienceHost = {}));
