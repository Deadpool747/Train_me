# Android HTTP note

If API calls fail on Android with cleartext/network errors after platform files are generated, open:
`android/app/src/main/AndroidManifest.xml`
and ensure the `<application>` tag contains:

```xml
android:usesCleartextTraffic="true"
```

Example:
```xml
<application
    android:name="${applicationName}"
    android:label="train_me_app"
    android:icon="@mipmap/ic_launcher"
    android:usesCleartextTraffic="true">
```
