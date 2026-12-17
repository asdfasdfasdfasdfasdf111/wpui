

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var MSAError = (function () {
        function MSAError() {
        }
        return MSAError;
    })();
    CloudExperienceHost.MSAError = MSAError;
    var MSATokenProviderManager = (function () {
        function MSATokenProviderManager(appView) {
            this._isInitialPageLoaded = false;
            this._platform = null;
            var isWAMActivity = false;
            if (!CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().isStarted()) {
                CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().start("msa-wam");
                isWAMActivity = true;
            }
            this._platform = null;
            this._appView = appView;
            this._msaUIHandler = new CloudExperienceHost.MSAUIHandlerInternal(appView);
            this._msaUIHandler.setIsWAMActivity(isWAMActivity);
            this._tokenBrokerOperation = this._msaUIHandler.getTokenOperation();
            this._webView = null;
            this._msaExtension = new MicrosoftAccount.Extension.ExtensionWorker();
            WinJS.Namespace.define("CloudExperienceHost", {
                getContext: this._getContext.bind(this)
            });
        }
        MSATokenProviderManager.prototype.start = function (args) {
            var webAccountProviderOperation;
            if (args.detail.kind === Windows.ApplicationModel.Activation.ActivationKind.webAccountProvider) {
                webAccountProviderOperation = args.detail.operation; 
            }
            else {
                throw new Error(ErrorNames.ActivationNotSupported);
            }
            if (webAccountProviderOperation == null) {
                throw new CloudExperienceHost.InvalidArgumentError();
            }
            this._platform = CloudExperienceHost.Environment.getPlatform();
            this._appView.loadCss();
            this._appView.showProgress().then(function () {
                this._initializeWebView().then(function () {
                    this._tokenBrokerOperation.webAccountProviderOperation = webAccountProviderOperation;
                    this._tokenBrokerOperation.loadUrlInWebView = this._loadURLInWebView.bind(this);
                    this._tokenBrokerOperation.stopListeningForVerificationCode = this._stopListeningForVerificationCode.bind(this);
                    var msaTokenProvider;
                    msaTokenProvider = new MicrosoftAccount.TokenProvider.Core.TokenProviderExecutor(this._tokenBrokerOperation);
                    msaTokenProvider.execute();
                }.bind(this));
            }.bind(this));
        };
        MSATokenProviderManager.prototype.resume = function (args) {
            this.start(args);
        };
        MSATokenProviderManager.prototype.checkpoint = function () {
        };
        MSATokenProviderManager.prototype.restart = function (uri) {
        };
        MSATokenProviderManager.prototype.onUnhandledException = function (e) {
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("onUnhandledException", e.detail.errorMessage);
            this._msaUIHandler.saveAuthStateAndCompleteWebFlow(CloudExperienceHost.AppResult.fail, null , null , null , null , null , null , null , null , "0xc0000144", "0xc0000144", null );
            return null;
        };
        MSATokenProviderManager.prototype._loadURLInWebView = function (url, contextParams, method, value) {
            this._isInitialPageLoaded = false;
            this._startListeningForVerificationCode();
            this._redirectToURL(url, contextParams, method, value);
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("_loadURLInWebView");
        };
        MSATokenProviderManager.prototype._startListeningForVerificationCode = function () {
            this._msaExtension.getVerificationCodeAsync().then(function (verificationCode) {
                if (verificationCode) {
                    this._tokenBrokerOperation.receivedVerificationCode = verificationCode;
                }
                else {
                    
                    this._tokenBrokerOperation.receivedVerificationCode = "-1";
                }
                this._stopListeningForVerificationCode();
            }.bind(this), function (e) {
                
                this._tokenBrokerOperation.receivedVerificationCode = "-1";
                this._stopListeningForVerificationCode();
            }.bind(this));
        };
        MSATokenProviderManager.prototype._stopListeningForVerificationCode = function () {
            if (this._msaExtension) {
                this._msaExtension.cancelVerificationCodeWait();
            }
        };
        MSATokenProviderManager.prototype._initializeWebView = function () {
            return new WinJS.Promise(function (completeDispatch, errorDispatch ) {
                this._webView = this._appView.createWebView();
                this._appView.cleanView();
                this._appView.getView().appendChild(this._webView);
                this._webView.focus();
                this._webView.addEventListener("MSWebViewNavigationCompleted", this._onNavigationCompleted.bind(this));
                var discovery = new CloudExperienceHost.Discovery();
                discovery.getApiRules().then(function (rules) {
                    var contractHandler = new CloudExperienceHost.ContractHandler(rules);
                    this._bridge = new CloudExperienceHost.Bridge(this._webView, contractHandler);
                    this._bridge.addEventListener(CloudExperienceHost.Events.done, this._onDone.bind(this));
                    this._bridge.addEventListener(CloudExperienceHost.Events.postDeviceTicketToUrl, this._onPostDeviceTicketToUrl.bind(this));
                    completeDispatch();
                }.bind(this), errorDispatch);
            }.bind(this));
            
        };
        MSATokenProviderManager.prototype._onPostDeviceTicketToUrl = function (data) {
            var targetUrl = data.targetUrl;
            var policy = data.policy;
            var guid = "D9AB8D3D-41EF-49AD-86CB-F036516A662D"; 
            this._appView.showProgress().then(function () {
                var msaExtension = new MicrosoftAccount.Extension.ExtensionWorker();
                msaExtension.getDeviceTicketForWebFlowAsync(targetUrl, policy, guid).done(function (result) {
                    this._onDeviceTicketRequestComplete(result.ResultUrl, result.Ticket, 0);
                }.bind(this), function (error) {
                    this._onDeviceTicketError(targetUrl, error.message, error.number);
                }.bind(this));
            }.bind(this));
        };
        
        MSATokenProviderManager.prototype._onDeviceTicketError = function (targetUrl, errorMsg, errorCode) {
            
            var logData = new Object;
            logData["errorCode"] = errorCode || null;
            logData["message"] = errorMsg || null;
            logData["targetUrl"] = targetUrl;
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("DeviceTicketError", JSON.stringify(logData));
            
            var error = null;
            switch (errorCode) {
                case -2147023665:
                    
                    error = Windows.Web.WebErrorStatus.serverUnreachable;
                    break;
            }
            
            var hr = this._numToHexString(errorCode, 4);
            var msaError = new CloudExperienceHost.MSAError();
            msaError.hr = hr;
            msaError.hrInternal = hr;
            msaError.msaUIHandler = this._msaUIHandler;
            msaError.hasInternetAccess = CloudExperienceHost.Environment.hasInternetAccess();
            this._appView.cleanView();
            this._appView.showProgress().then(function () {
                WinJS.UI.Pages.render("views/tokenManagerErrorHandler.html", this._appView.getView(), msaError).done(function () {
                    this._appView.showView().done(function () {
                    }.bind(this));
                }.bind(this));
            }.bind(this));
        };
        
        MSATokenProviderManager.prototype._numToHexString = function (errorCode, integerByteLength) {
            var integerBitLength = 8 * integerByteLength;
            var hexString = "undefined";
            if (errorCode < Math.pow(2, integerBitLength) && errorCode > -Math.pow(2, integerBitLength)) {
                if (errorCode > 0) {
                    hexString = "0x" + errorCode.toString(16);
                }
                else {
                    hexString = "0x" + (errorCode + Math.pow(2, integerBitLength)).toString(16);
                }
            }
            return hexString;
        };
        
        MSATokenProviderManager.prototype._onDeviceTicketRequestComplete = function (targetUrl, result, errorCode) {
            if (targetUrl) {
                this._loadURLInWebView(targetUrl, null, result ? "POST" : "GET", result);
            }
            else {
                this._onDeviceTicketError(targetUrl, result, errorCode);
            }
        };
        MSATokenProviderManager.prototype._redirectToURL = function (url, contextParams, method, value) {
            var httpRequestMessage;
            var httpMethod = (!(typeof (method) === 'undefined') && method.toUpperCase() === "POST") ? Windows.Web.Http.HttpMethod.post : Windows.Web.Http.HttpMethod.get;
            var uri = new Windows.Foundation.Uri(url);
            httpRequestMessage = new Windows.Web.Http.HttpRequestMessage(httpMethod, uri);
            if (!(typeof (value) === 'undefined')) {
                this._addDataToRequest(httpRequestMessage, null, value);
            }
            this._appendCustomHeaders(httpRequestMessage, contextParams);
            
            if (CloudExperienceHost.Environment.hasInternetAccess()) {
                this._webView.navigateWithHttpRequestMessage(httpRequestMessage);
            }
            else {
                this._onNavigationFailed(null);
            }
        };
        MSATokenProviderManager.prototype._appendCustomHeaders = function (httpRequestMessage, contextHeaders) {
            var context = CloudExperienceHost.getContext();
            httpRequestMessage.headers.append("hostApp", "CloudExperienceHost");
            httpRequestMessage.headers.append("cxh-correlationId", CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().getId());
            httpRequestMessage.headers.append("cxh-cxid", "TokenBroker");
            for (var key in context) {
                httpRequestMessage.headers.append("cxh-" + key, context[key]);
            }
            if (typeof (contextHeaders) !== 'undefined' && contextHeaders !== null) {
                for (var iterator = contextHeaders.first(); iterator.hasCurrent; iterator.moveNext()) {
                    httpRequestMessage.headers.append(iterator.current.key, iterator.current.value);
                }
            }
        };
        MSATokenProviderManager.prototype._addDataToRequest = function (httpRequestMessage, key, value) {
            if (httpRequestMessage.method === Windows.Web.Http.HttpMethod.get) {
                if (!key) {
                    throw new CloudExperienceHost.InvalidArgumentError("key cannot be empty for GET request");
                }
                httpRequestMessage.headers.append(key, value);
            }
            else {
                var content = !!key ? (key + "=" + value) : value;
                var contentType = "application/x-www-form-urlencoded";
                httpRequestMessage.content = new Windows.Web.Http.HttpStringContent(content, Windows.Storage.Streams.UnicodeEncoding.utf8, contentType);
            }
        };
        MSATokenProviderManager.prototype._onNavigationCompleted = function (eventInfo) {
            if (eventInfo.isSuccess === true) {
                if (!this._isInitialPageLoaded) {
                    this._appView.showView();
                    this._isInitialPageLoaded = true;
                }
            }
            else {
                this._onNavigationFailed(eventInfo);
            }
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("_onNavigationCompleted");
        };
        MSATokenProviderManager.prototype._getContext = function () {
            var context = new CloudExperienceHost.Context();
            context.host = "TokenBroker";
            context.protocol = "TokenBroker";
            context.source = "TokenBroker";
            context.platform = this._platform;
            return context;
        };
        MSATokenProviderManager.prototype._onDone = function (result) {
            
            var hr = null;
            var hrInternal = null;
            if (result == CloudExperienceHost.AppResult.fail) {
                hr = "0x801901f4"; 
                hrInternal = "0x80190005"; 
            }
            else {
                hr = "0x8000ffff"; 
                hrInternal = "0x80000008"; 
            }
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("_onDone", JSON.stringify(result));
            this._stopListeningForVerificationCode();
            this._handleNavigationError(hr, hrInternal);
        };
        MSATokenProviderManager.prototype._onNavigationFailed = function (eventInfo) {
            
            var hr = "0x80048842";
            
            var hrInternal = "0x800713AB";
            if (eventInfo) {
                hrInternal = this._onTranslateWebErrorStatus(eventInfo.webErrorStatus);
                CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("_onNavigationFailed_WebError", JSON.stringify(eventInfo.webErrorStatus));
            }
            this._handleNavigationError(hr, hrInternal);
            CloudExperienceHost.Telemetry.WebAppTelemetry.getInstance().logEvent("_onNavigationFailed", hrInternal);
        };
        MSATokenProviderManager.prototype._handleNavigationError = function (hr, hrInternal) {
            var msaError = new CloudExperienceHost.MSAError();
            msaError.hr = hr;
            msaError.hrInternal = hrInternal;
            msaError.msaUIHandler = this._msaUIHandler;
            msaError.hasInternetAccess = CloudExperienceHost.Environment.hasInternetAccess();
            
            if (hrInternal === "0x800704CF") {
                msaError.hasInternetAccess = false;
            }
            this._appView.cleanView();
            this._appView.showProgress().then(function () {
                
                WinJS.UI.Pages.render("views/tokenManagerErrorHandler.html", this._appView.getView(), msaError).done(function () {
                    this._appView.showView();
                }.bind(this));
            }.bind(this));
        };
        MSATokenProviderManager.prototype._onTranslateWebErrorStatus = function (navigationError) {
            var hrInternal = null;
            switch (navigationError) {
                case Windows.Web.WebErrorStatus.certificateCommonNameIsIncorrect:
                case Windows.Web.WebErrorStatus.certificateExpired:
                case Windows.Web.WebErrorStatus.certificateContainsErrors:
                case Windows.Web.WebErrorStatus.certificateRevoked:
                case Windows.Web.WebErrorStatus.certificateIsInvalid:
                    hrInternal = "0x80072F17"; 
                    break;
                case Windows.Web.WebErrorStatus.serverUnreachable:
                case Windows.Web.WebErrorStatus.timeout:
                case Windows.Web.WebErrorStatus.cannotConnect:
                case Windows.Web.WebErrorStatus.requestTimeout:
                case Windows.Web.WebErrorStatus.badGateway:
                case Windows.Web.WebErrorStatus.serviceUnavailable:
                case Windows.Web.WebErrorStatus.gatewayTimeout:
                    hrInternal = "0x800704CF"; 
                    break;
                case Windows.Web.WebErrorStatus.connectionAborted:
                case Windows.Web.WebErrorStatus.connectionReset:
                case Windows.Web.WebErrorStatus.disconnected:
                case Windows.Web.WebErrorStatus.operationCanceled:
                    hrInternal = "0x800704D4"; 
                    break;
                case Windows.Web.WebErrorStatus.httpToHttpsOnRedirection:
                    hrInternal = "0x80072f08"; 
                    break;
                case Windows.Web.WebErrorStatus.httpsToHttpOnRedirection:
                    hrInternal = "0x80072f07"; 
                    break;
                case Windows.Web.WebErrorStatus.hostNameNotResolved:
                    hrInternal = "0x800704D0"; 
                    break;
                case Windows.Web.WebErrorStatus.unexpectedStatusCode:
                case Windows.Web.WebErrorStatus.unexpectedRedirection:
                case Windows.Web.WebErrorStatus.unexpectedClientError:
                case Windows.Web.WebErrorStatus.unexpectedServerError:
                    hrInternal = "0x8007043B"; 
                    break;
                default:
                    hrInternal = "0x80190001"; 
            }
            return hrInternal;
        };
        return MSATokenProviderManager;
    })();
    CloudExperienceHost.MSATokenProviderManager = MSATokenProviderManager;
})(CloudExperienceHost || (CloudExperienceHost = {}));
