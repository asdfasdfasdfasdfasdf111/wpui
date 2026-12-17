/* 让 CloudExperienceHost（OOBE）的页面在普通浏览器里跑：
   1) WinJS.Resources.getString → 用 resources.pri 里拆出来的字符串
   2) CloudExperienceHost.Bridge.invoke → 本地 stub（原生 bridge 在浏览器里没有） */
(function () {
  var S = window.WPUI_OOBE_STRINGS || {};
  var T = window.WPUI_OOBE_TREE || {};

  function getString(id) {
    var k = String(id).toLowerCase();
    return { value: S[k] !== undefined ? S[k] : '', lang: 'zh-CN', empty: S[k] === undefined };
  }
  function patchResources() {
    if (window.WinJS && WinJS.Resources && !WinJS.Resources.__wpui) {
      WinJS.Resources.getString = getString;
      WinJS.Resources.__wpui = true;
    }
  }

  var MOCK = {
    'CloudExperienceHost.Globalization.Language.getPreferredLang': function () { return 'zh-CN'; },
    'CloudExperienceHost.Globalization.Language.getReadingDirection': function () { return 'ltr'; },
    'CloudExperienceHost.getContext': function () { return { platform: 'CloudExperienceHost.Platform.MOBILE', host: 'DEFAULT' }; },
    'CloudExperienceHost.Environment.hasInternetAccess': function () { return true; },
    'CloudExperienceHost.shouldShowEaseOfAccessControl': function () { return false; },
    'CloudExperienceHost.Telemetry.logEvent': function () { return null; },
    'CloudExperienceHost.LocalAccount.localizedStrings': function () { return JSON.stringify(T['localaccount'] || {}); },
    'CloudExperienceHost.Cortana.localizedStrings': function () { return JSON.stringify(T['cortana'] || {}); },
    'CloudExperienceHost.Hello.localizedStrings': function () { return JSON.stringify(T['hello'] || {}); },
    'CloudExperienceHost.RoamingSettings.localizedStrings': function () { return JSON.stringify(T['roamingsettings'] || {}); },
    'CloudExperienceHost.LocalNgc.localizedStrings': function () { return JSON.stringify(T['localngc'] || {}); },
    'CloudExperienceHost.OEMRegistration.localizedStrings': function () { return JSON.stringify(T['oemregistration'] || {}); },
    'CloudExperienceHost.OEMRegistrationInfo.getShouldShowOEMRegisration': function () { return false; }
  };

  function patchBridge() {
    var C = window.CloudExperienceHost;
    if (!C || !C.Bridge || !C.Bridge.prototype || C.Bridge.prototype.__wpui) return false;
    C.Bridge.prototype.invoke = function (funcName) {
      var f = MOCK[funcName];
      if (f) return WinJS.Promise.as(f.apply(null, Array.prototype.slice.call(arguments, 1)));
      if (window.console) console.log('[wpui-shim] unmocked invoke:', funcName);
      return WinJS.Promise.as(null);      // 不挂住
    };
    C.Bridge.prototype.__wpui = true;
    return true;
  }

  patchResources();
  if (!patchBridge()) {
    var n = 0, t = setInterval(function () { patchResources(); if (patchBridge() || ++n > 200) clearInterval(t); }, 1);
  }
  window.WPUI_OOBE_GETSTRING = getString;
})();
