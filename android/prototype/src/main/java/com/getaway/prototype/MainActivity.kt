package com.getaway.prototype

import android.app.Activity
import android.os.Bundle
import android.webkit.WebView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val web = WebView(this)
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true // the prototype keeps its state in localStorage
        setContentView(web)
        web.loadUrl("file:///android_asset/Getaway_Ocean_v7.html")
    }
}
