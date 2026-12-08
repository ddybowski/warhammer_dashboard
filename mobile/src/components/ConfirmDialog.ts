import { Alert } from 'react-native';

/** Okno potwierdzenia (ConfirmDialog na bazie Alert). Zwraca true po zatwierdzeniu. */
export function confirm(options: {
  title: string;
  message?: string;
  confirmLabel?: string;
  destructive?: boolean;
}): Promise<boolean> {
  return new Promise((resolve) => {
    Alert.alert(
      options.title,
      options.message,
      [
        { text: 'Anuluj', style: 'cancel', onPress: () => resolve(false) },
        {
          text: options.confirmLabel ?? 'OK',
          style: options.destructive ? 'destructive' : 'default',
          onPress: () => resolve(true),
        },
      ],
      { cancelable: true, onDismiss: () => resolve(false) },
    );
  });
}
