import * as ImagePicker from 'expo-image-picker';
import { Alert } from 'react-native';

import type { PickedImage } from '@/api/types';

function toPickedImage(asset: ImagePicker.ImagePickerAsset): PickedImage {
  const type = asset.mimeType ?? 'image/jpeg';
  const extension = type.split('/')[1] ?? 'jpg';
  const fallbackName = `zdjecie-${Date.now()}.${extension === 'jpeg' ? 'jpg' : extension}`;
  return { uri: asset.uri, name: asset.fileName || fallbackName, type };
}

const OPTIONS: ImagePicker.ImagePickerOptions = { mediaTypes: ['images'], quality: 0.8 };

async function fromCamera(): Promise<PickedImage | null> {
  const permission = await ImagePicker.requestCameraPermissionsAsync();
  if (!permission.granted) {
    Alert.alert('Brak uprawnień', 'Zezwól aplikacji na dostęp do aparatu w ustawieniach telefonu.');
    return null;
  }
  const result = await ImagePicker.launchCameraAsync(OPTIONS);
  return result.canceled ? null : toPickedImage(result.assets[0]);
}

async function fromLibrary(): Promise<PickedImage | null> {
  const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!permission.granted) {
    Alert.alert('Brak uprawnień', 'Zezwól aplikacji na dostęp do zdjęć w ustawieniach telefonu.');
    return null;
  }
  const result = await ImagePicker.launchImageLibraryAsync(OPTIONS);
  return result.canceled ? null : toPickedImage(result.assets[0]);
}

/** Pyta „aparat czy galeria?” i zwraca wybrane zdjęcie (albo null po anulowaniu). */
export function pickImage(): Promise<PickedImage | null> {
  return new Promise((resolve) => {
    const run = (action: () => Promise<PickedImage | null>) => () => {
      action().then(resolve, () => {
        Alert.alert('Błąd', 'Nie udało się pobrać zdjęcia.');
        resolve(null);
      });
    };
    Alert.alert(
      'Dodaj zdjęcie',
      'Skąd wziąć zdjęcie?',
      [
        { text: 'Zrób zdjęcie', onPress: run(fromCamera) },
        { text: 'Wybierz z galerii', onPress: run(fromLibrary) },
        { text: 'Anuluj', style: 'cancel', onPress: () => resolve(null) },
      ],
      { cancelable: true, onDismiss: () => resolve(null) },
    );
  });
}
