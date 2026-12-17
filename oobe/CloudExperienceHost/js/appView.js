

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    var AppView = (function () {
        function AppView(head, htmlRoot, view, progress) {
            this._head = head;
            this._view = view;
            this._progress = progress;
            this._htmlRoot = htmlRoot;
            this._htmlRoot.setAttribute('dir', CloudExperienceHost.Globalization.Language.getReadingDirection());
        }
        AppView.prototype.createWebView = function () {
            var webViewCtrl;
            webViewCtrl = document.createElement("x-ms-webview");
            webViewCtrl.style.height = "100%";
            webViewCtrl.style.width = "100%";
            return webViewCtrl;
        };
        AppView.prototype.cleanView = function () {
            WinJS.Utilities.empty(this._view);
        };
        AppView.prototype.getView = function () {
            return this._view;
        };
        AppView.prototype.showView = function () {
            
            this._progress.setAttribute("aria-hidden", "true");
            this._view.removeAttribute("aria-hidden");
            return WinJS.UI.Animation.crossFade(this._view, this._progress);
        };
        AppView.prototype.showProgress = function () {
            
            this._progress.removeAttribute("aria-hidden");
            this._view.setAttribute("aria-hidden", "true");
            return WinJS.UI.Animation.crossFade(this._progress, this._view);
        };
        AppView.prototype.loadCss = function () {
            var cssList = CloudExperienceHost.GetCssList(".", CloudExperienceHost.getContext()); 
            for (var i = 0; i < cssList.length; i++) {
                CloudExperienceHost.AddCssToHead(this._head, cssList[i]);
            }
        };
        AppView.prototype.getBoundingClientRect = function () {
            return this._view.getBoundingClientRect();
        };
        return AppView;
    })();
    CloudExperienceHost.AppView = AppView;
})(CloudExperienceHost || (CloudExperienceHost = {}));
