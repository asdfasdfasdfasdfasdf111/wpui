
(function () {
    "use strict";

    var bridge = new CloudExperienceHost.Bridge();
    var resources;
    var navFlow;
    var rdamJson = null;
    var racErrorExists = false; 
    var blockNext = false; 

    WinJS.UI.Pages.define("/RetailDemo/retailDemoSetup.html", {
        init: function (element, options) {
            var pagePromise = new WinJS.Promise(function (completeDispatch, errorDispatch, progressDispatch) {
                bridge.invoke("CloudExperienceHost.StringResources.getRetailDemoStrings").done(function (result) {
                    resources = JSON.parse(result);
                    completeDispatch();
                }, errorDispatch, progressDispatch);
            });
            var cssPromise = uiHelpers.LoadCssPromise(document.head, "..", bridge);
            var languagePromise = bridge.invoke("CloudExperienceHost.Globalization.Language.getPreferredLang").then(function (preferredLang) {
                _htmlRoot.setAttribute("lang", preferredLang);
            }, function () { });
            var dirPromise = bridge.invoke("CloudExperienceHost.Globalization.Language.getReadingDirection").then(function (dirVal) {
                _htmlRoot.setAttribute("dir", dirVal);
            }, function () { });
            return WinJS.Promise.join({ pagePromise: pagePromise, cssPromise: cssPromise, languagePromise: languagePromise, dirPromise: dirPromise });
        },

        ready: function (element, options) {
            
            rdamTitle.textContent = resources.rdamTitle;
            rdamText.textContent = resources.rdamText;
            racLegend.textContent = resources.racLegend;
            skuLegend.textContent = resources.skuLegend;

            
            racInput.addEventListener("change", function () {
                if (racErrorExists) {
                    racInput.classList.remove("inputState_error");
                    racError.parentNode.removeChild(racError);
                    racErrorExists = false;
                }
                while (skuSelect.firstChild) {
                    skuSelect.removeChild(skuSelect.firstChild);
                }
                skuSelect.disabled = true;

                
                if (racInput.value.match(/^[a-zA-Z\d]+$/)) {
                    blockNext = true;
                    racInput.disabled = true;
                    var ring = document.createElement("progress");
                    ring.id = "rdamProgress";
                    ring.className = "win-ring win-small";
                    progressContainer.appendChild(ring);
                    nextButton.classList.remove("button_primary");

                    
                    var options = {
                        url: "https://api.retaildemo.microsoft.com/v1/attributeconfig/rac/" + racInput.value,
                        responseType: "json"
                    };
                    WinJS.Promise.timeout(10000, bridge.invoke("WinJS.xhr", options)).then(
                        function (result) {
                            rdamJson = result.response;
                            if (rdamJson.RetailerSkus && (rdamJson.RetailerSkus.length > 0)) {
                                for (var i = 0; i < rdamJson.RetailerSkus.length; i++) {
                                    var option = document.createElement("option");
                                    option.textContent = rdamJson.RetailerSkus[i].SkuId;
                                    skuSelect.appendChild(option);
                                }

                                skuSelect.disabled = false;
                            }

                            racInput.disabled = false;
                            progressContainer.removeChild(rdamProgress);
                            nextButton.classList.add("button_primary");
                            blockNext = false;
                        },
                        function (error) {
                            if (error.message === "Canceled") {
                                showRacError(resources.errorRequestTimeout);
                                bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "RdamRequestTimeout");
                            } else {
                                showRacError(resources.errorInvalidRac);
                                bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "InvalidRac", racInput.value);
                            }

                            progressContainer.removeChild(rdamProgress);
                            racInput.disabled = false;
                        }
                    );
                } else if (racInput.value.length > 0) {
                    blockNext = true;
                    nextButton.classList.remove("button_primary");
                    showRacError(resources.errorInvalidRac);
                } else {
                    if (blockNext) {
                        nextButton.classList.add("button_primary");
                        blockNext = false;
                    }
                }
            });

            
            nextButton.addEventListener("click", function (eventInfo) {
                eventInfo.preventDefault();
                if (!blockNext && !racErrorExists) {
                    writeRacAndSkuAsyncThen(function () {
                        switch (navFlow) {
                            case "FRXRDX":
                                createRetailAdminThen(function () {
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                                }, function () {
                                    
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);
                                });
                                break;
                            case "FRXRDXMOB":
                            case "RDXRACSKU":
                                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                                break;
                            case "RDXPOSTOOBE":
                                createRetailAdminThen(function() {
                                    startPostOOBE();
                                }, function () {
                                    
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);                              
                                });
                                break;
                            default: 
                                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.abort);
                                break;
                        }
                    }, function (error) {
                        bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "RetailInfoSetterFailure", JSON.stringify({ number: error.number.toString(16), description: error.description }));
                        switch (navFlow) {
                            case "FRXRDX":
                                createRetailAdminThen(function () {
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                                }, function () {
                                    
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);
                                });
                                break;
                            case "RDXFRXMOB":
                                
                                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);
                                break;
                            case "RDXPOSTOOBE":
                                createRetailAdminThen(function() {
                                    startPostOOBE();
                                }, function () {
                                    
                                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);                              
                                });
                                break;
                            case "RDXRACSKU":
                                
                                break;
                            default: 
                                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.abort);
                                break;
                        }
                    });
                }
            });

            
            bridge.invoke("CloudExperienceHost.getContext").done(function (result) {
                navFlow = result.host;
                if ((navFlow === "FRXRDX") || (navFlow === "FRXRDXMOB")) {
                    nextButton.textContent = resources.nextButton;
                } else {
                    nextButton.textContent = resources.finishButton;
                }

                if (navFlow === "RDXRACSKU") {
                    
                    bridge.invoke("Windows.System.Profile.RetailInfo.properties", function (result) {
                        racInput.value = result.RetailAccessCode;
                    });
                }
            });

            easeOfAccessButton.addEventListener("click", function () {
                var rect = easeOfAccessButton.getBoundingClientRect();
                bridge.invoke("CloudExperienceHost.showEaseOfAccessFlyout", new CloudExperienceHost.ShowEaseOfAccessArgs(rect));
            });

            bridge.invoke("CloudExperienceHost.shouldShowInputSwitchButton").done(function (show) {
                if (!show) {
                    inputSwitcherButton.style.display = "none";
                }
            });

            inputSwitcherButton.addEventListener("click", function () {
                var rect = inputSwitcherButton.getBoundingClientRect();
                bridge.invoke("CloudExperienceHost.showInputSwitchFlyout", rect.left, rect.top, rect.right, rect.bottom);
            });

            
            bridge.invoke("CloudExperienceHost.Environment.hasInternetAccess").done(function (connected) {
                if (!connected) {
                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.abort);
                } else {
                    bridge.fireEvent(CloudExperienceHost.Events.visible, true);
                }
            }, function () { });

            
            function writeRacAndSkuAsyncThen(complete, error) {
                bridge.invoke("RetailDemo.Internal.RetailInfoSetter.setStringAsync", "RetailAccessCode", racInput.value)
                .then(function () {
                    var sku = "";
                    if (skuSelect.selectedIndex > -1) {
                        sku = skuSelect.options[skuSelect.selectedIndex].value;
                    }
                    return bridge.invoke("RetailDemo.Internal.RetailInfoSetter.setStringAsync", "SKU", sku);
                })
                .done(complete, error);
            }

            
            function createRetailAdminThen(complete, error) {
                var password = null;
                if (rdamJson && rdamJson.RetailerAccessCodes) {
                    password = rdamJson.RetailerAccessCodes[0].AdminPassword;
                }
                bridge.invoke("CloudExperienceHost.LocalAccount.createRetailAccount", password, true).done(complete, function (e) {
                    bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "CreateRetailAdminAccountFailure", JSON.stringify({ number: e.number.toString(16), description: e.description }));
                    if (e.number === -2147023580) { 
                        complete();
                    } else {
                        error();
                    }
                });
            }

            
            function startPostOOBE() {
                bridge.invoke("CloudExperienceHostBroker.RetailDemo.ConfigureRetailDemo.startPostOOBE").done(function () {
                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                }, function (error) {
                    bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "ConfigureRetailDemoFailure", JSON.stringify({number: error.number.toString(16), description: error.description}));
                    
                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);
                });
            }

            
            function showRacError(message) {
                racErrorExists = true;
                racInput.classList.add("inputState_error");
                var text = document.createElement("p");
                text.textContent = message;
                var tooltip = document.createElement("div");
                tooltip.className = "errorDialog-dialogRoot template-tooltip tooltipType_error";
                tooltip.appendChild(text);
                var dialog = document.createElement("div");
                dialog.id = "racError";
                dialog.className = "input-errorDialog";
                dialog.appendChild(tooltip);
                racInput.parentNode.appendChild(dialog);
            }
        }
    });
})();
