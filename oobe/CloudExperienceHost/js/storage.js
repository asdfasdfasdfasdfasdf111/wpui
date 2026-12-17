

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    (function (Storage) {
        (function (SharableData) {
            function _getShareContainer() {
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

            function addValue(name, value) {
                _getShareContainer().values[name] = value;
            }
            SharableData.addValue = addValue;

            function getValue(name) {
                return _getShareContainer().values[name];
            }
            SharableData.getValue = getValue;
        })(Storage.SharableData || (Storage.SharableData = {}));
        var SharableData = Storage.SharableData;
    })(CloudExperienceHost.Storage || (CloudExperienceHost.Storage = {}));
    var Storage = CloudExperienceHost.Storage;
})(CloudExperienceHost || (CloudExperienceHost = {}));

var CloudExperienceHost;
(function (CloudExperienceHost) {
    (function (Storage) {
        (function (PrivateData) {
            var Container = (function () {
                function Container() {
                }
                Container.getAppContainer = function () {
                    var appContainer;
                    var cxid = CloudExperienceHost.getCurrentNode().cxid;
                    if (Container._container.hasOwnProperty(cxid)) {
                        appContainer = Container._container[cxid];
                    } else {
                        appContainer = new Object;
                        Container._container[cxid] = appContainer;
                    }
                    return appContainer;
                };
                Container._container = new Object;
                return Container;
            })();

            function addItem(name, value) {
                Container.getAppContainer()[name] = value;
            }
            PrivateData.addItem = addItem;

            function getItem(name) {
                return Container.getAppContainer()[name];
            }
            PrivateData.getItem = getItem;
        })(Storage.PrivateData || (Storage.PrivateData = {}));
        var PrivateData = Storage.PrivateData;
    })(CloudExperienceHost.Storage || (CloudExperienceHost.Storage = {}));
    var Storage = CloudExperienceHost.Storage;
})(CloudExperienceHost || (CloudExperienceHost = {}));
