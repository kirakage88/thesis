import { start } from '../shared/start';
import { createPreviewEditApi, serverEditApi } from './editApi';
import { Logger } from './Logger';
import { createPreviewApi } from './previewApi';
import { createServerApi } from './serverApi';

const preview = new URLSearchParams(location.search).has('preview');
start(<Logger api={preview ? createPreviewApi() : createServerApi()} edit={preview ? createPreviewEditApi() : serverEditApi} />);
