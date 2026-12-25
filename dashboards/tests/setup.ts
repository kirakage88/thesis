// What the page expects from a browser and jsdom does not have. Charts and 3D are not drawn here.
import { vi } from 'vitest';

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
window.matchMedia = query => Object.assign(new EventTarget(), { matches: false, media: query, onchange: null, addListener() {}, removeListener() {} });
window.scrollTo = () => {};
class Observer { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } }
Object.assign(window, { ResizeObserver: Observer, IntersectionObserver: Observer });
Object.defineProperty(document, 'fonts', { value: { ready: Promise.resolve() } });
HTMLElement.prototype.hidePopover = () => {};
HTMLElement.prototype.scrollIntoView = () => {};
HTMLDialogElement.prototype.showModal = function () { this.open = true; };
HTMLDialogElement.prototype.close = function () { this.open = false; };

vi.mock('uplot', () => ({ default: vi.fn(class { setData = vi.fn(); setSize = vi.fn(); redraw = vi.fn(); destroy = vi.fn(); }) }));
vi.mock('../src/shared/crystal', () => ({ createCrystal: () => ({ setStatus() {}, dispose() {} }) }));
vi.mock('../src/dashboard/map/scene', () => ({ createCampus: () => ({ show() {}, setStatus() {}, hover() {}, names() {}, dispose() {} }) }));
