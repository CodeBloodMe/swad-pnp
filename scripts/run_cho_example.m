function run_cho_example(author_root, output_path)
    % The authors' demo inputs and parameters, with a headless output.
    pkg load image
    fftw('threads', 1);
    addpath(fullfile(author_root, 'code'));
    example = fullfile(author_root, 'examples', '1_city_night_view_synthetic');
    blurred = double(imread(fullfile(example, 'blurred.png'))) / 255;
    psf = double(imread(fullfile(example, 'psf.png')));
    psf = psf / sum(psf(:));
    start = tic();
    estimate = deconv_outlier(blurred, psf, 5 / 255, 0.003);
    seconds = toc(start);
    if any(~isfinite(estimate(:)))
        error('The released solver returned nonfinite values');
    end
    save('-mat-binary', output_path, 'estimate', 'seconds');
end
