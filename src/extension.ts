import * as vscode from 'vscode';

// activate() se llama una sola vez cuando la extensión se activa.
// VS Code la activa cuando el usuario abre el panel de Grasp
// o ejecuta alguno de los comandos registrados en package.json.
export function activate(context: vscode.ExtensionContext) {
    console.log('Grasp está activo.');

    // Registro del comando "Grasp: Abrir chat"
    // Por ahora solo muestra un mensaje. Se reemplazará en el Paso 3
    // cuando implementemos chatPanel.ts.
    const openChatCommand = vscode.commands.registerCommand('grasp.openChat', () => {
        vscode.window.showInformationMessage('Grasp: el chat se implementará en el Paso 3.');
    });

    // Registro del comando "Grasp: Explícame esto"
    // Por ahora solo muestra un mensaje. Se reemplazará en el Paso 7.
    const explainSelectionCommand = vscode.commands.registerCommand('grasp.explainSelection', () => {
        vscode.window.showInformationMessage('Grasp: "Explícame esto" se implementará en el Paso 7.');
    });

    // context.subscriptions asegura que los comandos se limpian
    // automáticamente cuando la extensión se desactiva.
    context.subscriptions.push(openChatCommand, explainSelectionCommand);
}

// deactivate() se llama cuando el usuario deshabilita o desinstala la extensión.
// Por ahora no hay nada que limpiar, pero la función debe existir.
export function deactivate() {}
