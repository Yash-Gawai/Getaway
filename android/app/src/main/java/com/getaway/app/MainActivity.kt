package com.getaway.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.ui.Modifier
import com.getaway.app.ui.AppViewModel
import com.getaway.app.ui.DetailScreen
import com.getaway.app.ui.GetawayTheme
import com.getaway.app.ui.HomeScreen
import com.getaway.app.ui.ResultsScreen
import com.getaway.app.ui.Screen
import com.getaway.app.ui.ThinkingScreen

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            GetawayTheme {
                Surface(Modifier.fillMaxSize()) {
                    BackHandler(enabled = vm.screen != Screen.HOME) { vm.back() }
                    when (vm.screen) {
                        Screen.HOME -> HomeScreen(vm)
                        Screen.THINKING -> ThinkingScreen(vm)
                        Screen.RESULTS -> ResultsScreen(vm)
                        Screen.DETAIL -> DetailScreen(vm)
                    }
                }
            }
        }
    }
}
